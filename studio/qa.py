"""Automated quality gate for a finished video. A check that could not run is reported as SKIP, never as a pass."""
from __future__ import annotations
import itertools, re, subprocess
import json
import cv2, numpy as np, soundfile as sf
from . import timeline
from .align import norm
from .assemble import captions
from .config import MODELS, Production, duration, file_sha, probe, read_json, read_yaml, write_json
from .mix import loudness

OK_LICENCES = {"public-domain", "cc0", "cc-by", "cc-by-sa", "no-known-restrictions", "us-gov", "own-work", "apache-2.0", "mit", "ofl", "odbl"}
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def _say(n):
    if n < 20: return [_ONES[n]]
    if n < 100: return [_TENS[n // 10]] + ([_ONES[n % 10]] if n % 10 else [])
    if n < 1000: return [_ONES[n // 100], "hundred"] + (_say(n % 100) if n % 100 else [])
    if n < 1_000_000: return _say(n // 1000) + ["thousand"] + (_say(n % 1000) if n % 1000 else [])
    return _say(n // 1_000_000) + ["million"] + (_say(n % 1_000_000) if n % 1_000_000 else [])


def spoken(text):
    """Normalise so '$235 million', '1906' and their spelled-out forms compare equal."""
    text = text.lower().replace("%", " percent ").replace("-", " ").replace("—", " ")
    text = re.sub(r"\$\s?([\d,.]+)( million| billion)?", r"\1\2 dollars", text)
    out = []
    for w in text.split():
        w = w.strip(".,;:!?\"'“”‘’()…")
        d = w.replace(",", "")
        if m := re.fullmatch(r"(1[789]|20)(\d\d)s?", d):
            out += _say(int(m[1])) + (_say(int(m[2])) if int(m[2]) else ["hundred"])
        elif re.fullmatch(r"\d+", d):
            out += _say(int(d))
        elif m := re.fullmatch(r"(\d+)(st|nd|rd|th)", d):
            out += _say(int(m[1]))
        else:
            out.append(norm(w))
    drop = {"and", "a", "the", ""}
    alias = {"first": "one", "second": "two", "third": "three", "eighteenth": "eighteen", "nineteenth": "nineteen", "dollar": "dollars", "adviser": "advisor"}
    return [alias.get(w, w) for w in out if w not in drop]


def wer(ref, hyp):
    d = np.arange(len(hyp) + 1)
    for i, r in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, h in enumerate(hyp, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (r != h))
    return d[-1] / max(1, len(ref))


def _ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *map(str, args)], capture_output=True, text=True).stderr


def check(prod: Production, video, tl, fast=False, draft=False):
    R = []

    def add(name, status, detail, items=()):
        R.append({"check": name, "status": status, "detail": detail, "items": list(items)[:40]})
        print(f"  {status:4} {name}: {detail}", flush=True)

    def gate(name, ok, detail, items=(), soft=False):
        add(name, "PASS" if ok else ("WARN" if soft else "FAIL"), detail, items)
    fps, scenes = tl["fps"], tl["scenes"]
    # --- file integrity
    pr = probe(video); v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    gate("streams", (v["width"], v["height"]) == tuple(x // 2 if draft else x for x in tl["size"]) and v["r_frame_rate"] == f"{fps}/1" and a["sample_rate"] == "48000",
         f"{v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} fps, {a['codec_name']} {a['sample_rate']} Hz")
    dv, da = float(v["duration"]), float(a["duration"])
    gate("duration", abs(dv - tl["duration"]) < 0.1 and abs(dv - da) < 0.15, f"video {dv:.2f}s, audio {da:.2f}s, timeline {tl['duration']:.2f}s")
    # One full decode: errors, freezes, black, with the picture at reduced size for speed.
    log = _ff(["-i", video, "-map", "0:v", "-vf", "scale=480:-2,freezedetect=n=0.0008:d=1.2,blackdetect=d=0.6:pix_th=0.06", "-f", "null", "-"])
    errs = [l for l in log.splitlines() if re.search(r"error|corrupt|invalid", l, re.I)]
    gate("decode", not errs, f"full decode, {len(errs)} errors", errs)
    fz = [(float(s), float(d)) for s, d in itertools.zip_longest(re.findall(r"freeze_start: ([\d.]+)", log), re.findall(r"freeze_duration: ([\d.]+)", log), fillvalue="nan")]
    fz = [(s, d if d == d else dv - s) for s, d in fz]  # ffmpeg prints no duration for a freeze that lasts to the end
    fz = [x for x in fz if x[1] > 1.2]
    gate("frozen_frames", not fz, f"{len(fz)} freezes over 1.2 s", [f"{s:.1f}s for {d:.1f}s" for s, d in fz])
    bk = [(float(s), float(d)) for s, d in re.findall(r"black_start:([\d.]+) black_end:[\d.]+ black_duration:([\d.]+)", log)]
    bad = [b for b in bk if b[0] + b[1] < dv - 0.2 and b[1] > 1.2]
    gate("black_frames", not bad, f"{len(bk)} black spans over 0.6 s, {len(bad)} over the 1.2 s limit mid-film", [f"{s:.1f}s for {d:.1f}s" for s, d in bk])
    # --- was this file made from the current script, storyboard, scenes and mix?
    built = read_json(prod.build / f"{video.stem}.built.json", {})
    try:
        now = json.loads(json.dumps(timeline.build(prod, write=False)[0])); why = "" if now == tl else "script, storyboard or manifest changed after the timeline was built"
    except SystemExit as e: why = str(e)
    if built.get("video") != file_sha(video) or built.get("timeline") != file_sha(prod.build / "timeline.json"): why = why or "film was not assembled from the current timeline"
    gate("film_is_current", not why, why or "film, timeline, script and storyboard belong together")
    # --- pictures
    cap, hashes, dark = cv2.VideoCapture(str(video)), [], []
    for sc in scenes:
        for i, s in enumerate(sc["shots"]):
            t = sc["start"] + (s["at"] + min(s["len"] * 0.6, s["len"] - 1)) / fps
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
            if not ok:
                dark.append(f"{sc['id']}#{i} unreadable"); continue
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            if np.percentile(g, 99) < 60:
                dark.append(f"{sc['id']}#{i} at {t:.1f}s nearly black")
            if s["type"] in ("film", "photo", "parallax"):
                k = cv2.resize(g[60:-60, 60:-60], (17, 16), interpolation=cv2.INTER_AREA)
                hashes.append((f"{sc['id']}#{i}", (k[:, 1:] > k[:, :-1]).flatten()))
    gate("legible_shots", not dark, f"{len(dark)} dark or unreadable shots", dark)
    dup = [f"{a[0]} ~ {b[0]}" for i, a in enumerate(hashes) for b in hashes[i + 1:] if (a[1] != b[1]).sum() < 34]
    gate("repeated_pictures", not dup, f"{len(dup)} near-identical shot pairs among {len(hashes)} picture shots", dup, soft=True)
    lens = np.array([s["len"] / fps for sc in scenes for s in sc["shots"]])
    long = [f"{sc['id']}#{i} {s['type']} {s['len']/fps:.1f}s" for sc in scenes for i, s in enumerate(sc["shots"]) if s["len"] / fps > (16 if s["type"] not in ("film", "photo", "parallax") else 12)]
    gate("pacing", not long, f"{len(lens)} shots, median {np.median(lens):.1f}s, longest {lens.max():.1f}s, {len(set(s['type'] for sc in scenes for s in sc['shots']))} shot types", long, soft=True)
    # --- sound
    L = loudness(video); I, TP = float(L["input_i"]), float(L["input_tp"])
    gate("loudness", -15 <= I <= -13 and TP <= -0.8, f"{I:.1f} LUFS integrated, {TP:.1f} dBTP true peak, LRA {float(L['input_lra']):.1f}")
    mj = built.get("mix", {})  # the mix inside this file, not the latest one on disk
    r = mj.get("speech_to_bed_db")
    gate("speech_over_music", r is not None and r >= 12, f"in the speech band, narration sits {r} dB above music and effects (minimum 12)")
    sil = re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_duration: ([\d.]+)", _ff(["-i", video, "-vn", "-af", "silencedetect=n=-55dB:d=2", "-f", "null", "-"]))
    gate("dead_air", not sil, f"{len(sil)} silent spans over 2 s", [f"{s}s for {d}s" for s, d in sil])
    # --- narration correctness and A/V sync, measured on the finished file by an independent recogniser pass
    if fast:
        add("narration_and_sync", "SKIP", "skipped by --fast")
    else:
        from faster_whisper import WhisperModel
        import difflib
        wav = prod.build / "qa16k.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
        x, _ = sf.read(wav, dtype="float32")
        model = WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(MODELS / "whisper"), local_files_only=True)
        segs, _ = model.transcribe(x, word_timestamps=True, language="en", beam_size=2, vad_filter=True)
        hw = [(w.word.strip(), w.start) for s in segs for w in s.words]
        ref_t = [(w, sc["start"] + a) for sc in scenes for w, a, b, s in sc["words"]]
        R1, H1 = spoken(" ".join(w for w, _ in ref_t)), spoken(" ".join(w for w, _ in hw))
        e = wer(R1, H1)
        sm = difflib.SequenceMatcher(None, R1, H1, autojunk=False)
        diffs = [f"script '{' '.join(R1[i1:i2])}' heard '{' '.join(H1[j1:j2])}'" for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        gate("narration_matches_script", e < 0.06, f"word error rate {e:.1%} over {len(R1)} words on the final mix", diffs)
        off = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [norm(w) for w, _ in ref_t], [norm(w) for w, _ in hw], autojunk=False).get_opcodes():
            if op == "equal":
                off += [hw[j][1] - ref_t[i][1] for i, j in zip(range(i1, i2), range(j1, j2))]
        off = np.array(off)
        gate("audio_sync", abs(np.median(off)) < 0.1 and np.percentile(np.abs(off), 95) < 0.45, f"median offset {np.median(off)*1000:.0f} ms, 95th percentile {np.percentile(np.abs(off),95)*1000:.0f} ms over {len(off)} words")
    # --- captions
    cs = captions(tl)
    bad = [f"{a:.1f}s {len(t)/(b-a):.0f} cps" for a, b, t in cs if len(t) / max(.01, b - a) > 23] + [f"{a:.1f}s long line" for a, b, t in cs if max(map(len, t.split("\n"))) > 44]
    bad += [f"{x[0]:.1f}s overlap" for x, y in zip(cs, cs[1:]) if x[1] > y[0]]
    same = norm("".join(t.replace("\n", "") for _, _, t in cs).replace(" ", "")) == norm("".join(w for sc in scenes for w, *_ in sc["words"]))
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:s:0", "-f", "srt", "-"], capture_output=True, text=True).stdout
    got = norm("".join(l for l in r.splitlines() if "-->" not in l and not l.strip().isdigit()))  # what the file really carries
    same = same and got == norm("".join(l for *_, t in cs for l in t.splitlines() if not l.strip().isdigit()))
    gate("captions", not bad and same, f"{len(cs)} cues, script text complete in the file's caption track: {same}, {len(bad)} readability problems", bad)
    # --- rights
    man, used = prod.manifest(), {y["asset"] for sc in scenes for s in sc["shots"] for y in [s] + [p for p in s.get("panels", []) if isinstance(p, dict)] if y.get("asset")}
    if (prod.dir / "thumbnail.yaml").exists():
        used |= {t["asset"] for t in read_yaml(prod.dir / "thumbnail.yaml")["variants"] if t.get("asset")}
    bad = []
    for u in sorted(used):
        m = man.get(u, {})
        for k in ("source_url", "licence", "credit", "rights_note", "sha256"):
            if not m.get(k): bad.append(f"{u}: no {k}")
        if m.get("licence") not in OK_LICENCES: bad.append(f"{u}: licence '{m.get('licence')}' not on the allow-list")
        p = prod.dir / m.get("path", "?")
        if not p.exists(): bad.append(f"{u}: file missing")
        elif not fast and m.get("sha256") and file_sha(p) != m["sha256"]: bad.append(f"{u}: file changed since it was cleared")
    gate("asset_provenance", not bad, f"{len(used)} assets used, {len(bad)} problems", bad)
    if fast: add("asset_hashes", "SKIP", "files not compared with their cleared hashes (--fast)")
    # --- upload package
    from .package import fingerprint
    if (prod.dir / "metadata.yaml").exists():
        built = read_json(prod.out / "youtube_metadata.json", {}).get("built_from")
        gate("package_current", built == fingerprint(prod, tl), "title, description, credits and chapters match this version of the film" if built else "no upload package, or one made before this check existed; run `package`")
    else: add("package_current", "SKIP", "no metadata.yaml, so no upload package to check")
    # --- facts
    fc = prod.dir / "research" / "factcheck.yaml"
    if not fc.exists():
        add("fact_check", "FAIL", "research/factcheck.yaml is missing")
    else:
        claims = read_yaml(fc)["claims"]; by = {str(c["id"]): c for c in claims}
        ref = {str(c) for s in prod.segments() for c in s.get("claims", [])}
        bad = [f"{c}: referenced by the script but not checked" for c in sorted(ref - set(by))]
        bad += [f"{c['id']}: {c['status']}: {c['claim'][:90]}" for c in claims if str(c["id"]) in ref and c["status"] not in ("supported", "supported_with_caveat")]
        thin = [f"{c['id']}: {len(c.get('sources', []))} source(s)" for c in claims if str(c["id"]) in ref and len(c.get("sources", [])) < 1]
        gate("fact_check", not bad and not thin, f"{len(ref)} claims in the script, {len(bad)} unsupported, {len(thin)} unsourced, {sum(c['status']=='supported_with_caveat' for c in claims)} with caveats", bad + thin)
        un = [s["id"] for s in prod.segments() if not s.get("claims") and not s.get("no_claims")]
        gate("claims_mapped", not un, f"{len(un)} segments neither cite claims nor are marked no_claims", un, soft=True)
    n = {k: sum(r["status"] == k for r in R) for k in ("PASS", "WARN", "FAIL", "SKIP")}
    rep = {"video": str(video), "sha256": file_sha(video), "metadata_sha256": file_sha(prod.out / "youtube_metadata.json") if (prod.out / "youtube_metadata.json").exists() else None, "summary": n, "verdict": "FAIL" if n["FAIL"] else "INCOMPLETE" if n["SKIP"] else "PASS", "checks": R}
    write_json(prod.out / "qa_report.json", rep)
    md = [f"# Automated QA: {prod.slug}", "", f"**{rep['verdict']}**: {n['PASS']} passed, {n['WARN']} warnings, {n['FAIL']} failed, {n['SKIP']} skipped.", "",
          "These checks cover integrity, sound, sync, rights records and fact-check coverage. They do not judge whether the film is good; see `review.md`.", "", "| Check | Result | Detail |", "|---|---|---|"]
    md += [f"| {r['check']} | {r['status']} | {r['detail']} |" for r in R] + [""]
    for r in R:
        if r["items"]:
            md += [f"### {r['check']}", ""] + [f"- {i}" for i in r["items"]] + [""]
    (prod.out / "qa_report.md").write_text("\n".join(md), encoding="utf-8")
    print("QA verdict:", rep["verdict"], n)
    return rep
