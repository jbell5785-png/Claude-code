# Decisions and failed approaches

## Decisions
| Decision | Why |
|---|---|
| Files, not a database or queue | One person has to be able to open, read and fix any stage |
| Four agents only: researcher, asset researcher, fact-checker, reviewer | Each needs independence or parallelism. Writing and direction stay together because hand-offs lost the thread |
| Storyboard cues are spoken phrases | Any edit or new voice re-times pictures, captions and effects without touching the storyboard |
| One rendered file per scene, named by content hash | An interruption costs one scene. A changed line re-renders one scene |
| Remotion for graphics, OpenCV and ffmpeg for photographs and film | Camera moves inside a browser are slow and jittery. Pre-rendered plates are smooth |
| Local voice, transcription and depth models | They were the only options with no account and no spending |
| Synthesised score and effects | Nothing to license and no library music to trigger claims |
| Automated checks and human-style review kept apart | Checks can prove a file is sound. They cannot prove a film is good |
| Real archive only, no generated scenes | Honest, and cheaper than defending realistic synthetic footage in a history film |
| Films and research stay out of this repository | It is public |

## What failed, and the fix
| Problem | Fix |
|---|---|
| Whisper's own file loader broke with the installed PyAV | Pass it 16 kHz arrays |
| Plate workers froze: Python forked after the depth model had started threads | Start workers with `spawn` |
| ffmpeg `-shortest` cut the film at the last caption | Mux with an explicit duration. QA caught this one |
| QA flagged still title cards as frozen | Gave cards a slow push instead of loosening the check |
| The speech-over-music check counted sub-bass rumble as competition | Measure 250 to 5000 Hz. It then still failed, correctly, so ducking was made deeper |
| The street map showed the bay as land | Draw planar rings. d3 reads clockwise rings as "everything except this" |
| Vertical teasers failed: ffmpeg rejects `d=.4` | Write `d=0.4`. Found by the first real test of that command |
| Wikimedia refuses rapid downloads | Fetch slowly, prefer the Library of Congress and the Internet Archive |

## Not done, deliberately
- **Phonon-31M voice**: a promising free model. Installing it was refused by the session's safety check, so it was not tried. Needs a person's approval.
- **Scraping YouTube** for competitor data: against its terms. Use the official API or vidIQ once connected.
- **Fully automatic publishing**: YouTube's rules on inauthentic content make an unreviewed channel a business risk.
