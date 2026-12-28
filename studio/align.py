"""Word timings for each narration segment, aligned to the *script* wording.

The recogniser's output is used twice: for timing, and as an independent check that the voice really said
the script (word error rate goes into the QA report)."""
from __future__ import annotations
import difflib, re
import numpy as np, soundfile as sf
from .config import MODELS, Production, digest, read_json, write_json


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _match(script, heard):
    """Give each script word a (start, end), interpolating where the recogniser differed (e.g. numerals)."""
    a, b = [norm(w) for w in script], [norm(h[0]) for h in heard]
    t = [None] * len(script)
    err = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                t[i] = [heard[j][1], heard[j][2]]
        else:
            err += max(i2 - i1, j2 - j1)
            if i2 > i1 and j2 > j1:
                s, e = heard[j1][1], heard[j2 - 1][2]
                lens = np.array([max(1, len(x)) for x in a[i1:i2]], float)
                c = np.concatenate([[0], np.cumsum(lens) / lens.sum()])
                for k, i in enumerate(range(i1, i2)):
                    t[i] = [s + (e - s) * c[k], s + (e - s) * c[k + 1]]
    return t, err


def _fill(t, dur):
    n, i = len(t), 0
    while i < n:
        if t[i] is None:
            j = i
            while j < n and t[j] is None:
                j += 1
            s = t[i - 1][1] if i else 0.0
            e = max(s + 0.02, t[j][0] if j < n else dur)
            for k in range(i, j):
                t[k] = [s + (e - s) * (k - i) / (j - i), s + (e - s) * (k - i + 1) / (j - i)]
            i = j
        i += 1
    return t


def align(prod: Production, model="base.en"):
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    d = prod.dir / "audio" / "narration"
    idx, tim = read_json(d / "index.json", {}), read_json(d / "timing.json", {})
    m = None
    for s in prod.segments():
        words = s["text"].split()
        e = idx[s["id"]]; h = digest(e["hash"], words, model, 2, *([e["audio"]] if "audio" in e else []))
        if tim.get(s["id"], {}).get("hash") == h:
            continue
        m = m or WhisperModel(model, device="cpu", compute_type="int8", download_root=str(MODELS / "whisper"), local_files_only=True)
        x, sr = sf.read(d / f"{s['id']}.wav", dtype="float32")
        segs, _ = m.transcribe(resample_poly(x, 1, 3).astype("float32"), word_timestamps=True, language="en", beam_size=3,
                               condition_on_previous_text=False)
        heard = [(w.word.strip(), w.start, w.end) for sg in segs for w in sg.words]
        t, err = _match(words, heard)
        t = _fill(t, len(x) / sr)
        tim[s["id"]] = {"hash": h, "dur": len(x) / sr, "words": [[w, round(a, 3), round(b, 3)] for w, (a, b) in zip(words, t)],
                        "heard": " ".join(x[0] for x in heard), "wer_raw": round(err / max(1, len(words)), 3)}
        write_json(d / "timing.json", tim)
        print(f"  aligned {s['id']} raw_wer={tim[s['id']]['wer_raw']}", flush=True)
    print(f"alignment: {len(tim)} segments")
