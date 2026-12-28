"""Captions, scene concatenation and final mux."""
from __future__ import annotations
import re, shutil
from .config import REMOTION, Production, file_sha, read_json, run, write_json
from .mix import key as mix_key


def ts(t, vtt=False):
    ms = int(round(t * 1000))
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}{'.' if vtt else ','}{ms%1000:03}"


def captions(tl, max_line=42, max_dur=6.0, max_cps=19):
    """Script wording (not recogniser output), broken at punctuation, two lines at most."""
    cues = []
    for sc in tl["scenes"]:
        by = {}
        for w, a, b, s in sc["words"]:
            by.setdefault(s, []).append((w, a + sc["start"], b + sc["start"]))
        for words in by.values():
            cur = []
            for i, w in enumerate(words):
                cur.append(w)
                txt = " ".join(x[0] for x in cur)
                nxt = words[i + 1] if i + 1 < len(words) else None
                end_sent = bool(re.search(r"[.?!][\"”’]?$", w[0])) and not re.fullmatch(r"[\"“‘]?[A-Z]\.", w[0])  # "J." is an initial
                soft = bool(re.search(r"[,;:—][\"”’]?$", w[0])) and len(txt) > max_line and len(txt) / max(.1, w[2] - cur[0][1]) <= 21  # a fast clause stays with the next one
                if not nxt or len(txt) + 1 + len(nxt[0]) > 2 * max_line - 4 or (end_sent and len(txt) > 20) or soft or nxt[2] - cur[0][1] > max_dur:
                    cues.append([cur[0][1], cur[-1][2], txt]); cur = []
    for i, c in enumerate(cues):  # hold long enough to read, never overlapping the next cue
        lim = cues[i + 1][0] - 0.04 if i + 1 < len(cues) else tl["duration"]
        c[1] = max(c[1], min(lim, max(c[1] + 0.35, c[0] + len(c[2]) / max_cps, c[0] + 1.0)))
        c[1] = min(c[1], lim)
    for p, c in zip(cues, cues[1:]):  # a fast cue may appear up to 0.4 s early if the one before it can spare the time
        short = len(c[2]) / max_cps - (c[1] - c[0])
        if short > 0:
            d = min(0.4, short, max(0, c[0] - 0.04 - p[0] - max(1.0, len(p[2]) / max_cps)))  # includes any silence before it
            c[0] -= d; p[1] = min(p[1], c[0] - 0.04)

    def wrap(s):
        if len(s) <= max_line:
            return s
        w, best = s.split(), None
        for i in range(1, len(w)):
            a, b = " ".join(w[:i]), " ".join(w[i:])
            score = abs(len(a) - len(b)) + 50 * max(0, max(len(a), len(b)) - max_line) - 6 * a.endswith((",", ".", ";"))
            if best is None or score < best[0]:
                best = (score, a + "\n" + b)
        return best[1]
    return [(a, b, wrap(t)) for a, b, t in cues]


def build(prod: Production, tl, draft=False):
    out = prod.out; out.mkdir(parents=True, exist_ok=True)
    sd = prod.build / ("scenes_draft" if draft else "scenes")
    idx = read_json(sd / ("index.draft.json" if draft else "index.json"))
    missing = [s["id"] for s in tl["scenes"] if not idx or not (sd / idx.get(s["id"], "?")).exists()]
    if idx and idx.get("_timeline") != file_sha(prod.build / "timeline.json"):
        raise SystemExit(f"The rendered scenes belong to an older timeline. Run `studio render {prod.slug}`.")
    if missing:
        raise SystemExit(f"Scenes not rendered for this timeline: {missing}. Run `studio render {prod.slug}`.")
    mj = read_json(prod.build / "mix.json", {})
    if mj.get("key") != mix_key(prod, tl) or mj.get("master_sha256") != file_sha(prod.build / "master.wav"):
        raise SystemExit(f"The sound mix is out of date or unfinished. Run `studio mix {prod.slug}`.")
    lst = prod.build / "concat.txt"
    lst.write_text("".join(f"file '{(sd / idx[s['id']]).resolve()}'\n" for s in tl["scenes"]))
    cs = captions(tl)
    srt = out / f"{prod.slug}.en.srt"
    srt.write_text("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(cs, 1)), encoding="utf-8")
    final = out / (f"{prod.slug}.draft.mp4" if draft else f"{prod.slug}.mp4")
    tmp = final.with_suffix(".part.mp4")
    # Never use -shortest here: the caption track ends with the last word and would cut the ending off.
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", prod.build / "master.wav", "-i", srt,
         "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-c:s", "mov_text",
         "-metadata:s:s:0", "language=eng", "-metadata:s:a:0", "language=eng", "-movflags", "+faststart", "-t", f"{tl['duration']:.3f}", tmp])
    tmp.replace(final)
    write_json(final.parent.parent / "build" / f"{final.stem}.built.json", {"video": file_sha(final), "timeline": file_sha(prod.build / "timeline.json"), "mix": mj})
    print(f"assembled {final} ({final.stat().st_size/1e6:.0f} MB), {len(cs)} caption cues")
    return final


def share(prod: Production, mb=95, height=720):
    """A small copy for phones and messages. Archive grain is costly, so it is softened here; the master is untouched."""
    src = prod.out / f"{prod.slug}.mp4"; out = prod.out / f"{prod.slug}.small.mp4"
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]).stdout)
    kbps = int(mb * 8000 / dur - 128); log = prod.build / "share"
    if kbps < 250:
        raise SystemExit(f"{mb} MB is too small for {dur/60:.0f} minutes")
    vf = ["-vf", f"scale=-2:{height}:flags=area,hqdn3d=3:2:6:6", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-maxrate", f"{kbps*2}k", "-bufsize", f"{kbps*4}k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    run(["ffmpeg", "-y", "-v", "error", "-i", src, *vf, "-pass", "1", "-an", "-f", "null", "/dev/null"])
    run(["ffmpeg", "-y", "-v", "error", "-i", src, *vf, "-pass", "2", "-map", "0:v", "-map", "0:a", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out])
    print(f"small copy: {out} ({out.stat().st_size/1e6:.0f} MB, {kbps} kbps video)")
