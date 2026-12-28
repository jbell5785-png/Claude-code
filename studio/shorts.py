"""Vertical 9:16 teasers cut from a finished film. shorts.yaml:
  shorts: [{id, title, from: "<sceneId>@<cue>", to: "<sceneId>@<cue>", focus: 0.5, shot_focus: {3: 0.9}}]
The scene is rendered again without its wide-screen labels. Pictures are cropped to 4:5 around `focus`; graphics and documents are
shown at full width so nothing is cut off. Behind is a blurred copy, with large word-timed captions and the picture credit below.
Cues are the same spoken phrases storyboards use, so cuts land on words, not timestamps."""
from __future__ import annotations
import copy
from .config import REMOTION, Production, read_json, read_yaml, run, write_json
from .timeline import make_resolver

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Alignment,MarginL,MarginR,MarginV,BorderStyle,Outline,Shadow
Style: Cap,Inter,76,&H00D6E6EF,&H00100C0B,&H00000000,1,2,70,70,330,1,6,0
Style: Hot,Inter,76,&H002F45E0,&H00100C0B,&H00000000,1,2,70,70,330,1,6,0
Style: Title,Inter,62,&H00D6E6EF,&H00100C0B,&H00000000,1,8,70,70,150,1,5,0
Style: Credit,Inter,30,&H00B4C2CC,&H00100C0B,&H00000000,0,8,40,40,1652,1,3,0
[Events]
Format: Layer,Start,End,Style,Text
"""


PICTURE = {"photo", "parallax", "film"}


def plain(tl, ids):
    """The timeline cut to the scenes needed, without the labels and credits placed for a wide frame."""
    out = {**tl, "scenes": [copy.deepcopy(s) for s in tl["scenes"] if s["id"] in ids]}
    for sc in out["scenes"]:
        sc["overlays"] = []
        for x in sc["shots"]: x["credit"] = ""
    return out


def _t(s):
    return f"{int(s//3600)}:{int(s//60%60):02}:{s%60:05.2f}"


def build(prod: Production):
    tl = read_json(prod.build / "timeline.json"); by = {s["id"]: s for s in tl["scenes"]}
    film = prod.out / f"{prod.slug}.mp4"; d = prod.out / "shorts"; d.mkdir(parents=True, exist_ok=True)

    def at(c):
        sid, cue = c.split("@", 1); sc = by[sid]
        return sc["start"] + make_resolver(sc["words"], sc["segs"], sc["frames"] / tl["fps"], sid)(cue)
    todo = read_yaml(prod.dir / "shorts.yaml")["shorts"]
    for s in todo:
        if s["from"].split("@")[0] != s["to"].split("@")[0]: raise SystemExit(f"{s['id']}: a Short must start and end in one scene")
    sd = prod.build / "shorts"; write_json(prod.build / "timeline.shorts.json", plain(tl, {s["from"].split("@")[0] for s in todo}))
    run(["node", REMOTION / "render.mjs", "scenes", prod.build / "timeline.shorts.json", sd])
    idx = read_json(sd / "index.json")
    for s in todo:
        a, b = at(s["from"]), at(s["to"]); sc0 = by[s["from"].split("@")[0]]; off = a - sc0["start"]
        if not 12 <= b - a <= 60: raise SystemExit(f"{s['id']}: {b-a:.0f}s; keep Shorts between 12 and 60 s")
        W = [(w, sc["start"] + x - a, sc["start"] + y - a) for sc in tl["scenes"] for w, x, y, _ in sc["words"] if a - .05 <= sc["start"] + x < b - .05]
        ev, i = [f"Dialogue: 0,{_t(0)},{_t(b-a)},Title,{s['title']}"], 0
        while i < len(W):
            j = i + 1  # up to 3 words a card, never across a sentence end
            while j < len(W) and j - i < 3 and not W[j - 1][0].rstrip('"”’').endswith((".", "?", "!", ",")): j += 1
            end = W[j][1] if j < len(W) and W[j][1] - W[j - 1][2] < .5 else W[j - 1][2] + .15
            ev.append(f"Dialogue: 1,{_t(W[i][1])},{_t(end)},Cap,{' '.join(w for w, *_ in W[i:j])}"); i = j
        wide = []
        for x in sc0["shots"]:
            t0, t1 = max(0, x["at"] / tl["fps"] - off), min(b - a, (x["at"] + x["len"]) / tl["fps"] - off)
            if t1 - t0 < .05: continue
            if x["type"] not in PICTURE: wide.append(f"between(t,{t0:.3f},{t1:.3f})")
            elif x.get("credit") and t1 - t0 > 1: ev.append(f"Dialogue: 0,{_t(t0)},{_t(t1)},Credit,{x['credit']}")
        G = "+".join(wide) or "0"
        ass = prod.build / f"{s['id']}.ass"; ass.write_text(HEAD + "\n".join(ev), encoding="utf-8")
        f = str(float(s.get("focus", .5)))
        for k, v in (s.get("shot_focus") or {}).items():  # {shot number in the scene, from 0: focus}, for a picture framed off-centre
            x = sc0["shots"][int(k)]; f = f"if(between(t,{x['at']/tl['fps']-off:.3f},{(x['at']+x['len'])/tl['fps']-off-.001:.3f}),{float(v)},{f})"
        out = d / f"{s['id']}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{off:.3f}", "-t", f"{b-a:.3f}", "-i", sd / idx[sc0["id"]], "-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", film, "-filter_complex",
             f"[0:v]split=3[x][y][z];[x]scale=-2:1920,crop=1080:1920,gblur=40,eq=brightness=-0.16[bg];[y]crop=ih*4/5:ih:'(iw-ih*4/5)*({f})':0,scale=1080:1350[fg];"
             f"[z]crop=iw*.86:ih,scale=1080:-2[w];[bg][fg]overlay=0:285:enable='not({G})'[p];[p][w]overlay=0:(H-h)/2-60:enable='{G}',ass={ass}[v]",
             "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-af", f"afade=t=out:st={b-a-0.4:.2f}:d=0.4", "-movflags", "+faststart", out])
        print(f"short: {out} {b-a:.0f}s")
