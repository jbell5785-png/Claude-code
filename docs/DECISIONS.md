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
| Both halves of stereo cards showed on screen | The recorded crop was not being applied to photographs. It now applies to every shot by default. Found by looking at frames, not by a check |
| A genuine quotation was used to mean something its author did not | The independent fact-checker caught it. Checkers now read the passage around a quotation, not only the quotation |
| Archive pictures were cleared but wrongly dated for the scene (a 1908 picture for a 1907 bank run) | Each asset record carries a caution, and the shot's on-screen credit gives the true date |
| The first full cut passed nearly every automatic check and still had 36 real defects | Four reviewers with different briefs plus a verifier, then a second pass. Plan for two passes on every film |
| The upload package was built before the last corrections, so the description carried withdrawn claims | The package stores a fingerprint of what it was built from. QA fails if it no longer matches |
| The interest-rate chart drew ahead of the voice, and left out an earlier rise that complicates the story | The line now stops at each point until it is spoken, and the chart shows the whole period |
| Changing one chart re-rendered every scene | A scene's cache key now covers only the shot types it uses |
| Fast lines gave captions too quick to read | Fast clauses stay with the next one, and a cue may appear up to 0.4 s early. The reading-speed limit was not changed |
| After a stopped render, a corrected film could be assembled from the old scenes, and QA passed it | A code reviewer proved it with a stand-in. Scenes, mix and film now record what they were made from, and QA has a `film_is_current` check |
| A line changed in the script but not re-recorded was fact-checked in its new form while the film still spoke the old one | The timeline step stops until `voice` is run |
| Shorts were cropped straight from the finished wide film | Labels, stamps and documents were cut in half. The scene is now rendered again without wide-screen labels, and graphics are shown at full width |
| Wikimedia refuses rapid downloads | Fetch slowly, prefer the Library of Congress and the Internet Archive |

## Not done, deliberately
- **Phonon-31M voice**: a promising free model. Installing it was refused by the session's safety check, so it was not tried. Needs a person's approval.
- **Scraping YouTube** for competitor data: against its terms. Use the official API or vidIQ once connected.
- **Fully automatic publishing**: YouTube's rules on inauthentic content make an unreviewed channel a business risk.
