# Studio

An AI-assisted production line for researched documentary videos. Claude Code does the judgement work (research, writing, direction, review). Plain Python, ffmpeg and Remotion do everything repeatable. The hand-offs are YAML files you can read and edit.

It makes finished 1080p films with narration, an original score, archive film and photographs, animated maps and documents, captions, thumbnails, metadata, credits, a rights record and an automated quality report. It does **not** publish: a person has to approve each film first.

## Start
```bash
./setup.sh                        # once per machine. Safe to repeat. Needs about 3 GB. Ubuntu, Debian or Windows with WSL
./studio.sh all _demo --draft     # 1 minute. Proves the whole pipeline works
```
No account or API key is needed.

## Make a film
In Claude Code:
```
/find-topic loss-adjusted             # scored shortlist with evidence
/make-film loss-adjusted <topic>      # the full process, stopping at quality gates
/review-film <slug>                   # independent critique of a finished film
```
By hand, or to resume after an interruption:
```bash
./studio.sh all <slug>                # voice > plates > render > mix > assemble > package > qa
./studio.sh all <slug> --from render  # resume from a step. Unchanged work is reused
./studio.sh stills <slug> --only s03@4.2   # look at one moment without rendering
./studio.sh shorts <slug>             # vertical teasers
./studio.sh share <slug>              # small copy for phones and messages
./studio.sh fetch <slug>              # download archive films the manifest lists but this machine lacks
./studio.sh retention <slug> curve.csv     # YouTube Studio export to notes on each scene
./studio.sh status <slug>
```

## Where things are
| | |
|---|---|
| `productions/<slug>/output/` | Finished film, captions, thumbnails, description, tags, credits, QA report |
| `productions/<slug>/research/` | Claims with sources and quotations, fact-check report |
| `productions/<slug>/script.yaml`, `storyboard.yaml` | What is said, and what is seen |
| `productions/<slug>/assets/manifest.yaml` | Source, licence and rights note for every picture |
| `channels/<name>/channel.yaml` | A channel's voice, colours and style rules |

Film folders, research and business notes are **not** stored in this public repository (see `.gitignore`). Keep your own copy of them.

## Common changes
- **Different voice:** edit `voice:` in the channel file. ElevenLabs is supported but costs money, so it also needs a key and `--allow-spend`.
- **Fix one line of narration:** edit it in `script.yaml` and run `all` again. Pictures and captions re-time themselves, because the storyboard refers to spoken words and not to timestamps.
- **New channel:** copy a folder in `channels/`.
- **New kind of graphic:** add a component in `remotion/src/shots/`.

## Publishing
Off by default, and it stays off until you do all of this yourself: watch the film, write `approval.yaml`, enable publishing in the channel file, and supply YouTube credentials. Uploads are always private. `studio/publish.py` explains the steps. It has not been tested against the live service.

## Read next
`STATUS.md` what works and what does not. `docs/ROADMAP.md` what to do next. `docs/ARCHITECTURE.md` file formats. `docs/DECISIONS.md` why it is built this way, and what failed.
