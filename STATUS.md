# Status

Last updated 28 December 2026. "Tested" means it was run and its output looked at, not that the code exists.

## Implemented and tested
| Part | How it was tested |
|---|---|
| Narration (Kokoro, local) | 66 segments recorded for the first film. Each is transcribed back and compared with the script |
| Word timings and cue phrases | Checked against the audio in the pipeline test |
| Moving photographs, archive film excerpts, depth parallax | First film and pipeline test |
| Motion graphics: clause, telegram, ledger, bars, line, scale, chain, route map, city map, prints, titles, overlays | Each viewed in real frames |
| Score, sound effects, ducking, loudness | Measured by QA. Not yet judged by a human ear |
| Assembly, captions, chapters, description, credits, tags | Pipeline test and first film |
| Thumbnails | Three options rendered and viewed |
| Vertical Shorts | Three made from the first film and viewed. The first version cut labels in half and was rebuilt |
| Automated QA | Has caught real faults. See `docs/DECISIONS.md` |
| Caching and resuming | Runs stopped part-way and resumed from the unchanged work |
| Unit tests | 14, all passing |
| `setup.sh` | Fresh copy of the repository on the same Ubuntu machine, without `uv`: installed in 3 minutes, then the pipeline test passed 18 of 18 checks |
| Restoring archive films (`fetch`) | Downloaded one film, identical to the original, and refused one with a wrong checksum. Stills that were converted from TIFF must be restored from a backup |
| Small copies (`share`) | First film: 2 GB down to 96 MB |
| First film, complete | 13 min 23 s. Final QA: 18 passed, 1 warning (pacing), 0 failed. Three separate review rounds, all by AI. No person has watched it |
| Upload package matches the film | QA check, added after a stale description nearly shipped |

## Implemented, partly tested
| Part | What is missing |
|---|---|
| Retention analysis | Only run on made-up figures. Needs a real YouTube Studio export |
| `setup.sh` on other systems | ffmpeg and FluidSynth were already present in the test, so the `apt-get` step did not run. Not tried on WSL or macOS |
| Second film | Script only, second draft after fact-checking. Not storyboarded or voiced |
| Multi-channel | The code takes any channel file. Only one channel exists |
| `find-topic`, `make-film` and other skills | Describe the process that made the first film. Not yet used from a fresh session |

## Implemented, not tested
| Part | Why |
|---|---|
| `publish` | No YouTube credentials. Off by default, needs a human-written approval file, uploads as private only |
| ElevenLabs voice | Paid. Refuses to run without `--allow-spend`. Known gap: once recorded, unchanged lines still ask for the flag |

## Planned
See `docs/ROADMAP.md`.

## Blocked, waiting for a person
| Item | What is needed |
|---|---|
| Stricter publishing gate | Read `docs/proposals/README.md` and accept or refuse it. Do this before publishing is switched on |
| Publishing | A YouTube channel, a Google Cloud project with OAuth credentials, and your approval of the film |
| vidIQ research | The connector is installed but its sign-in was never finished |
| Better free voice (Phonon) | The session's safety check refused the install. Needs your approval |
| Listening check | Nobody has heard the narration. Automated checks cannot judge delivery |
| Channel name | "Loss Adjusted" needs a trademark and handle search |
