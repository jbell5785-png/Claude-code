---
name: make-film
description: Produce a complete film from a chosen topic, from research to checked video. Use when asked to make, produce or continue a film or production.
---
Resume, don't restart: run `./studio.sh status <slug>` and look at which files exist. Each stage hands over a file; the next stage starts only when its gate is met.

| Stage | Who | Output | Gate |
|---|---|---|---|
| 1 Research | 3 `researcher` agents in parallel | `research/claims_*.yaml` | central claim has a primary or academic source |
| 2 Assets | 2 `asset-researcher` agents, with stage 1 | `assets/manifest.yaml` (merged) | about 40 cleared stills or film excerpts, looked at |
| 3 Script | you, with `write-script` | `script.yaml` | read aloud in one breath per sentence; every fact has a claim id |
| 4 Fact check | `fact-checker` agent | `research/factcheck.yaml` | nothing unsupported or wrong |
| 5 Voice | `./studio.sh voice` | narration and word timings | look at `heard` for any segment with raw_wer over 0.15 |
| 6 Storyboard | you, with `storyboard` | `storyboard.yaml` | `./studio.sh timeline` has no errors; stills looked at; a second `fact-checker` agent has checked every on-screen word, date, credit and label |
| 7 Produce | `./studio.sh all <slug> --from plates` | `output/<slug>.mp4` | render complete |
| 8 QA and review | `./studio.sh qa`, `film-reviewer` agent, and `review-film` | `qa_report.md`, `review.md` | QA verdict PASS; no open blockers |
| 9 Package | `metadata.yaml`, `thumbnail.yaml`, `shorts.yaml` | description, thumbnails, Shorts | a person approves |

Stop at stage 9. Publishing is a person's decision.
Plan for two passes. The first full cut always shows problems that stills hide: archive title cards inside a clip, heads cut off by a move, figures that vanish as they land. Package after the last script or metadata change, not before.
Fix order after review: facts, then story, then readability, then polish. Re-run only from the step you changed (`--from`).
