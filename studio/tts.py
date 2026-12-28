"""Narration. One WAV per script segment, cached by content hash, so editing a line re-voices only that line.

Providers: kokoro (default; Apache-2.0 weights, local CPU, zero cost) and elevenlabs (paid; needs
ELEVENLABS_API_KEY and an explicit --allow-spend, so an unattended run can never incur charges)."""
from __future__ import annotations
import os
import numpy as np, soundfile as sf
from .config import MODELS, Production, digest, file_sha, read_json, write_json

SR = 48000
_kokoro = None


def _get_kokoro():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    return _kokoro


def _voice_style(k, spec):
    """'bm_george' or a blend such as 'bm_george:0.6+am_michael:0.4'."""
    if "+" not in spec:
        return spec.split(":")[0]
    parts = [p.split(":") for p in spec.split("+")]
    tot = sum(float(w) for _, w in parts)
    return sum(k.get_voice_style(n) * (float(w) / tot) for n, w in parts).astype(np.float32)


def kokoro(text, v):
    from scipy.signal import resample_poly
    k = _get_kokoro()
    x, sr = k.create(text, voice=_voice_style(k, v["id"]), speed=float(v.get("speed", 1.0)), lang=v.get("lang", "en-us"))
    assert sr == 24000
    return resample_poly(x, 2, 1).astype(np.float32)


def elevenlabs(text, v):
    import requests
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("elevenlabs needs ELEVENLABS_API_KEY")
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{v['id']}?output_format=pcm_48000",
                      headers={"xi-api-key": key}, json={"text": text, "model_id": v.get("model", "eleven_multilingual_v2")}, timeout=180)
    r.raise_for_status()
    return np.frombuffer(r.content, dtype="<i2").astype(np.float32) / 32768


PROVIDERS = {"kokoro": (kokoro, False), "elevenlabs": (elevenlabs, True)}


def _trim(x, thr=0.004, pad=int(0.03 * SR)):
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - pad): idx[-1] + int(0.12 * SR)]


def synth(prod: Production, only=None, allow_spend=False, force=False):
    v = prod.voice()
    fn, paid = PROVIDERS[v.get("provider", "kokoro")]
    if paid and not allow_spend:
        raise SystemExit(f"{v['provider']} costs money; re-run with --allow-spend to authorise it")
    out = prod.dir / "audio" / "narration"
    out.mkdir(parents=True, exist_ok=True)
    idx = read_json(out / "index.json", {})
    made = 0
    for s in prod.segments():
        if only and s["id"] not in only:
            continue
        # `say` overrides spelling for pronunciation only; captions always use `text`.
        say = " ".join((s.get("say") or s["text"]).split())
        sv = {**v, **s.get("voice", {})}
        h = digest(say, sv)
        wav = out / f"{s['id']}.wav"
        if not force and wav.exists() and idx.get(s["id"], {}).get("hash") == h:
            continue
        x = _trim(fn(say, sv))
        if idx.pop(s["id"], None): write_json(out / "index.json", idx)  # until the new file is complete, nothing vouches for it
        x *= 0.7 / max(1e-6, np.abs(x).max())
        sf.write(wav, x, SR, subtype="PCM_24")
        idx[s["id"]] = {"hash": h, "dur": len(x) / SR, "audio": file_sha(wav)}
        write_json(out / "index.json", idx)
        made += 1
        print(f"  voiced {s['id']} {len(x)/SR:.1f}s", flush=True)
    total = sum(idx[s["id"]]["dur"] for s in prod.segments() if s["id"] in idx)
    print(f"narration: {made} new, {total/60:.2f} min of speech")
