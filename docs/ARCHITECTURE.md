# Architecture

## Idea
Claude Code does the judgement: research, writing, direction, review. Plain code does everything repeatable. They meet in YAML files that a person can read and edit. There is no server, database or queue; the state of a film is the files in its folder.

```
topic ─► research/claims_*.yaml ─► script.yaml ─► factcheck.yaml ─► narration + word timings
             assets/manifest.yaml ─────────────► storyboard.yaml ◄──┘
storyboard ─► timeline.json ─► plates (Python/OpenCV/ffmpeg) ─► scenes (Remotion) ─┐
                         └───► score + effects + mix (NumPy, FluidSynth) ──────────┴► film ─► QA ─► package ─► person
```

| Step | Module | Notes |
|---|---|---|
| voice | `tts.py`, `align.py` | one WAV per segment; Whisper gives word times, matched back to script wording |
| timeline | `timeline.py` | turns spoken-phrase cues into frames; refuses unknown cues, assets and unplaced narration |
| plates | `plates.py` | camera moves, depth parallax, film restoration and grading |
| render | `remotion/render.mjs` | one file per scene, named by content hash, so interruption loses one scene at most |
| mix | `music.py`, `sfx.py`, `mix.py` | original score and synthesised effects, ducking, -14 LUFS master |
| assemble | `assemble.py` | captions, concatenation, mux |
| package | `package.py`, `shorts.py` | description, chapters, credits, thumbnails, vertical teasers |
| qa | `qa.py` | 18 checks on the finished file; tied to it by hash |
| publish | `publish.py` | disabled; see its docstring for the gates |

**A new channel** is a new `channels/<name>/channel.yaml` (voice, theme colours, style rules). **A new format** is usually a new storyboard. **A new graphic** is one component registered in `remotion/src/shots/index.tsx` or `overlays.tsx`.

## Files
`script.yaml` segments: `id, text, say?, pause?, claims?, no_claims?, voice?`
`assets/manifest.yaml` assets: `id, path, title, date, source_url, licence, rights_note, credit, sha256, crop?`

`storyboard.yaml`:
```yaml
scenes:
- id: s01
  chapter: The quake        # optional; becomes a YouTube chapter
  segs: [n01, n02]          # narration spoken in this scene, in order
  lead: 0.3                 # silence before speech; tail: after; min: least length
  music: {mood: dread, level: 0}   # starts a cue; omit to continue; none to stop
  fadeIn: 12                # frames; also fadeOut
  shots:                    # each runs until the next one's `at`
  - {type: film, asset: market, in: 95, speed: 1, y: .4}
  - {at: "the ground", type: parallax, asset: aerial, from: {x: .4, y: .5, w: .6}, to: {x: .5, y: .5, w: .4}, dissolve: .5}
  overlays: [{type: slug, at: 0.5, until: "the ground", place: San Francisco, time: 5:12 a.m.}]
  sfx: [{id: rumble, at: "the ground -0.5", dur: 7, gain: 2}]
```
Cue syntax is in the docstring of `studio/timeline.py`.

## Shots
Any shot: `at, dissolve, flash`. A framing is `{x, y, w}`: centre and width as fractions of the (cropped) image.

| type | fields |
|---|---|
| film | `asset, in, speed, zoom, x, y, crop, look, gamma, dim, credit` |
| photo, parallax | `asset, from, to, crop, look, gamma, ease, dim, depth, sway` |
| prints | `panels: [{asset, at, x, y, w, rot, name, caption}]` photographs on a desk, positions in % |
| title, chapter, end | `title, sub, channel` / `title, sub` / `channel, line, next, credits` |
| clause | `heading, body, marks: [{text, at, style: mark or strike}], note, size` |
| telegram | `header, to, text, cps, note` |
| ledger | `title, cols, rows: [{at, a, b, c, hot}], note` |
| bars | `title, sub, items: [{label, value, at, hot, display}], prefix, suffix, max, note` |
| line | `title, data, yMin, yMax, yTicks, xTicks, unit, marks, step, until, note` |
| scale | `title, total, parts: [{label, value, at, color, display}], note` one bar split into parts |
| chain | `title, links: [{label, sub, at, mark, weak}], note` recurring cause-and-effect motif |
| route | `cam: [{at, lon, lat, scale}], places, routes: [{from, to, at, until, color}], title, note` globe |
| city | `geo, center, scale, burn: {at, until}, origins, places, title, note` street map with a spreading area |

Overlays (`at`, `until`): `slug, lower, figure, phrase, stamp, quote, credit, callout`. Fields are at the top of each component in `remotion/src/overlays.tsx`.
Looks: `bone, cold, ember, none`. Moods and effect names: `studio/music.py` (`MOODS`) and `studio/sfx.py` (`LIB`).

## Choices that matter
- **Few agents.** Four, each where independence or parallelism earns its cost: research, assets, fact-check, review. Writing and directing stay in one head because splitting them loses the thread.
- **Local voice, transcription and depth.** Not a principle: they are the only options that need no account and no spending. The voice is one line of config to replace.
- **Synthesised score and effects.** Nothing to license, and no Content ID claims from library music.
- **Per-scene rendering.** Caching and recovery matter more than a single elegant render.
