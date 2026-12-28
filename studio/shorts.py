"""Vertical 9:16 teasers cut from a finished film. shorts.yaml:
  shorts: [{id, title, from: "<sceneId>@<cue>", to: "<sceneId>@<cue>", focus: 0.5}]
The picture is cropped to 4:5 around `focus`, on a blurred copy of itself, with large word-timed captions.
Cues are the same spoken phrases storyboards use, so cuts land on words, not timestamps."""
from __future__ import annotations
from .config import Production, read_json, read_yaml, run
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
[Events]
Format: Layer,Start,End,Style,Text
"""


def _t(s):
    return f"{int(s//3600)}:{int(s//60%60):02}:{s%60:05.2f}"


def build(prod: Production):
    tl = read_json(prod.build / "timeline.json"); by = {s["id"]: s for s in tl["scenes"]}
    film = prod.out / f"{prod.slug}.mp4"; d = prod.out / "shorts"; d.mkdir(parents=True, exist_ok=True)

    def at(c):
        sid, cue = c.split("@", 1); sc = by[sid]
        return sc["start"] + make_resolver(sc["words"], sc["segs"], sc["frames"] / tl["fps"], sid)(cue)
    for s in read_yaml(prod.dir / "shorts.yaml")["shorts"]:
        a, b = at(s["from"]), at(s["to"])
        if not 12 <= b - a <= 60: raise SystemExit(f"{s['id']}: {b-a:.0f}s; keep Shorts between 12 and 60 s")
        W = [(w, sc["start"] + x - a, sc["start"] + y - a) for sc in tl["scenes"] for w, x, y, _ in sc["words"] if a - .05 <= sc["start"] + x < b - .05]
        ev, i = [f"Dialogue: 0,{_t(0)},{_t(b-a)},Title,{s['title']}"], 0
        while i < len(W):
            j = i + 1  # up to 3 words a card, never across a sentence end
            while j < len(W) and j - i < 3 and not W[j - 1][0].rstrip('"”’').endswith((".", "?", "!", ",")): j += 1
            end = W[j][1] if j < len(W) and W[j][1] - W[j - 1][2] < .5 else W[j - 1][2] + .15
            ev.append(f"Dialogue: 1,{_t(W[i][1])},{_t(end)},Cap,{' '.join(w for w, *_ in W[i:j])}"); i = j
        ass = prod.build / f"{s['id']}.ass"; ass.write_text(HEAD + "\n".join(ev), encoding="utf-8")
        f = float(s.get("focus", .5)); out = d / f"{s['id']}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", film, "-filter_complex",
             f"[0:v]split[x][y];[x]scale=-2:1920,crop=1080:1920,gblur=40,eq=brightness=-0.16[bg];[y]crop=ih*4/5:ih:(iw-ih*4/5)*{f}:0,scale=1080:1350[fg];[bg][fg]overlay=0:285,ass={ass}[v]",
             "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-af", f"afade=t=out:st={b-a-0.4:.2f}:d=0.4", "-movflags", "+faststart", out])
        print(f"short: {out} {b-a:.0f}s")
