# Studio: an AI-assisted documentary company

Turns a researched idea into a finished, checked YouTube film. One codebase, many channels.

## Hard rules
- **Never publish or upload.** `./studio.sh publish` is gated on a human-written `approval.yaml` and only ever uploads as private. Never write that file, enable publishing in `channel.yaml`, or change those gates yourself.
- **Never spend money.** Paid providers need `--allow-spend`; only a person's explicit request justifies it.
- **This GitHub repo is public.** `productions/*` (except `_demo`), `docs/research/` and `docs/business/` are git-ignored on purpose. Never force-add them.
- **Every factual sentence in a script cites a claim id** that `research/factcheck.yaml` marks `supported` or `supported_with_caveat`. If a claim fails, change the script, not the check.
- **Every asset needs a manifest entry** with source page, licence, rights note (US and UK) and sha256. No entry, no use.
- **No AI-generated picture may pass as archive.** Re-enactments and illustrative graphics are labelled on screen.
- Never lower a QA threshold to get a pass. If a check is wrong, fix the measurement and say why in the commit.

## Commands
```
./setup.sh                              # tools, Python env, models, npm (idempotent)
./studio.sh all <slug> [--from STEP]    # voice > plates > render > mix > assemble > package > qa
./studio.sh all <slug> --draft          # half size, for a quick look
./studio.sh stills <slug> --only s03@4.2,s05@1   # frames at scene@second: use before every full render
./studio.sh share <slug> --mb 95         # small copy for phones; the master is about 2 GB
./studio.sh shorts|status|retention ...
.venv/bin/python -m pytest -q           # unit tests, seconds
./studio.sh all _demo --draft           # full pipeline test, about 1 minute
```
Every step caches by content hash, so re-running is cheap and only changed work repeats.

## Layout
- `studio/` Python pipeline. `remotion/` motion graphics: shots in `src/shots/`, overlays in `src/overlays.tsx`.
- `channels/<name>/channel.yaml` identity: voice, theme, style rules. Nothing channel-specific belongs in code.
- `productions/<slug>/`: `production.yaml`, `script.yaml`, `storyboard.yaml`, `metadata.yaml`, `thumbnail.yaml`, `shorts.yaml`, `research/`, `assets/`, `audio/`, `build/` (disposable), `output/` (deliverables).
- `docs/ARCHITECTURE.md` file formats and shot reference. `STATUS.md` what works, what is untested. `docs/DECISIONS.md` why, and failed approaches.

## Working method
- Use the skills: `find-topic`, `make-film` (the whole process with its gates), `write-script`, `storyboard`, `review-film`.
- Storyboards use spoken phrases as cues, never frame numbers.
- Look at real frames before calling anything finished. A passing render is not a good film.
- Update `STATUS.md` when something changes state, and `docs/DECISIONS.md` when an approach fails.
