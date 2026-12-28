"""Resolve the storyboard against real narration timings.

Storyboards never contain frame numbers. Every `at:`/`until:` is a cue, resolved here to scene seconds:
  1.5              seconds from scene start
  start | end      scene boundaries
  "#n03"           start of narration segment n03
  "locked inside"  the moment those words are spoken (add ~2 for the 2nd occurrence, e.g. "gold ~2")
Any string cue may end in an offset: "the library +0.4".
So re-voicing or editing a line re-times every picture, caption and sound effect automatically."""
from __future__ import annotations
import copy, re
from .align import norm
from .config import PUBLIC, ROOT, Production, digest, file_sha, read_json, write_json

PLATES = ("photo", "parallax", "film")


class CueError(ValueError):
    pass


def make_resolver(words, segs, dur, where=""):
    toks = [norm(w[0]) for w in words]

    def cue(c):
        if isinstance(c, (int, float)):
            return float(c)
        off, occ = 0.0, 1
        s = str(c).strip()
        if m := re.search(r"\s([+-]\d*\.?\d+)$", s):
            off, s = float(m[1]), s[:m.start()].strip()
        if m := re.search(r"\s~(\d+)$", s):
            occ, s = int(m[1]), s[:m.start()].strip()
        if s == "start":
            return max(0, off)
        if s == "end":
            return dur + off
        if s.startswith("#"):
            if s[1:] not in segs:
                raise CueError(f"{where}: no segment {s} in this scene")
            return max(0, segs[s[1:]] + off)
        want = [norm(w) for w in s.split() if norm(w)]
        for i in range(len(toks) - len(want) + 1):
            if want and toks[i:i + len(want)] == want:
                occ -= 1
                if not occ:
                    return max(0, words[i][1] + off)
        raise CueError(f"{where}: cue {c!r} is not spoken in this scene")
    return cue


def _walk(o, fn):
    if isinstance(o, dict):
        return {k: (fn(v) if k in ("at", "until") else _walk(v, fn)) for k, v in o.items()}
    if isinstance(o, list):
        return [_walk(v, fn) for v in o]
    return o


def build(prod: Production, write=True):
    sb, seg = prod.storyboard(), {s["id"]: s for s in prod.segments()}
    tim = read_json(prod.dir / "audio" / "narration" / "timing.json", {})
    man, fps = prod.manifest(), prod.fps
    errors, scenes, jobs, used, t0 = [], [], [], [], 0
    pub = PUBLIC / prod.slug
    for sc in sb["scenes"]:
        t, words, starts = float(sc.get("lead", 0.3)), [], {}
        for sid in sc.get("segs", []):
            if sid not in tim or sid not in seg:
                errors.append(f"{sc['id']}: segment {sid} missing or not voiced"); continue
            used.append(sid)
            if [w[0] for w in tim[sid]["words"]] != seg[sid]["text"].split():
                errors.append(f"{sc['id']}: the text of {sid} changed after it was voiced; run `voice` first"); continue
            starts[sid] = t
            words += [[w, a + t, b + t, sid] for w, a, b in tim[sid]["words"]]
            t += tim[sid]["dur"] + float(seg[sid].get("pause", 0.35))
        dur = round(max(t + float(sc.get("tail", 0.15)), float(sc.get("min", 0))) * fps) / fps
        cue = make_resolver(words, starts, dur, sc["id"])

        def safe(c):
            try:
                return round(cue(c) * fps)
            except CueError as e:
                errors.append(str(e)); return 0
        shots = [_walk(copy.deepcopy(s), safe) for s in sc["shots"]]
        n = round(dur * fps)
        for i, s in enumerate(shots):
            s.setdefault("at", 0)
            nxt = shots[i + 1].get("at", 0) if i + 1 < len(shots) else n
            over = round(float(shots[i + 1].get("dissolve", 0)) * fps) if i + 1 < len(shots) else 0
            s["len"] = min(n, nxt + over) - s["at"]  # overlap under the next shot's dissolve
            s["dissolve"] = round(float(s.get("dissolve", 0)) * fps)
            if nxt <= s["at"]:
                errors.append(f"{sc['id']} shot {i}: zero or negative length (cues out of order?)"); continue
            layers = [s] + [x for x in s.get("panels", []) if isinstance(x, dict)]
            for y in layers:
                if y.get("asset") and y["asset"] not in man:
                    errors.append(f"{sc['id']} shot {i}: unknown asset {y['asset']}")
                elif y.get("asset") and s["type"] in PLATES:
                    src = prod.dir / man[y["asset"]]["path"]
                    if not src.exists():
                        errors.append(f"asset file missing: {src}"); continue
                    cfg = {k: v for k, v in s.items() if k in ("from", "to", "crop", "look", "gamma", "depth", "sway", "ease", "levels", "in",
                                                               "speed", "zoom", "x", "y", "sharpen", "denoise", "deflicker")}
                    if man[y["asset"]].get("crop"):  # the clean picture area recorded with the asset, unless the shot sets its own
                        cfg.setdefault("crop", man[y["asset"]]["crop"])
                    cfg["kind"] = s["type"]
                    h = digest(file_sha(src), cfg, s["len"], fps, prod.size, "p3")
                    s["src"] = f"{prod.slug}/plates/{h}.mp4"
                    s["credit"] = s.get("credit", man[y["asset"]].get("credit", ""))
                    jobs.append((str(src), str(pub / "plates" / f"{h}.mp4"), s["len"], fps, prod.size, cfg))
                elif y.get("asset"):
                    a = man[y["asset"]]; src = prod.dir / a["path"]
                    if not src.exists():
                        errors.append(f"asset file missing: {src}"); continue
                    y["src"] = f"{prod.slug}/stills/{y['asset']}.{digest(file_sha(src), a.get('crop'), a.get('levels', True))}.jpg"
        scenes.append({"id": sc["id"], "chapter": sc.get("chapter"), "start": t0 / fps, "frames": n, "fps": fps, "shots": shots,
                       "overlays": [_walk(copy.deepcopy(o), safe) for o in sc.get("overlays", [])],
                       "sfx": [_walk(copy.deepcopy(o), safe) for o in sc.get("sfx", [])],
                       "music": sc.get("music"), "segs": starts, "words": [[w, round(a, 3), round(b, 3), s] for w, a, b, s in words]})
        t0 += n
    missing = [s for s in seg if s not in used]
    if missing:
        errors.append(f"narration segments never placed in the storyboard: {missing}")
    if len(used) != len(set(used)):
        errors.append("a narration segment is used twice")
    if errors:
        raise SystemExit("Storyboard errors:\n  " + "\n  ".join(errors))
    tl = {"slug": prod.slug, "fps": fps, "size": prod.size, "frames": t0, "duration": t0 / fps, "theme": prod.channel.get("theme", {}), "scenes": scenes}
    if not write:
        return tl, jobs
    write_json(prod.build / "timeline.json", tl)
    print(f"timeline: {len(scenes)} scenes, {sum(len(s['shots']) for s in scenes)} shots, {t0/fps/60:.2f} min")
    return tl, jobs


def export_stills(prod, tl):
    """Down-sized stills for assets that Remotion draws itself (prints, portraits, documents)."""
    import cv2
    from .plates import load_still
    man, d = prod.manifest(), PUBLIC / prod.slug / "stills"
    d.mkdir(parents=True, exist_ok=True)
    for sc in tl["scenes"]:
        for s in sc["shots"]:
            for y in [s] + [x for x in s.get("panels", []) if isinstance(x, dict)]:
                if y.get("src", "").endswith(".jpg"):
                    a, p = man[y["asset"]], PUBLIC / y["src"]
                    src = prod.dir / a["path"]
                    if p.exists():
                        continue
                    img = load_still(src, a.get("crop"), a.get("levels", True))
                    k = min(1, 2400 / max(img.shape[:2]))
                    tmp = p.with_suffix(".part.jpg"); cv2.imwrite(str(tmp), cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92]); tmp.replace(p)
