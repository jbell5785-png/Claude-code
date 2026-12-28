---
name: storyboard
description: Design or revise the pictures, graphics, sound and music for a film in storyboard.yaml. Use after the script is voiced.
---
Read `docs/ARCHITECTURE.md` (shot and overlay reference) and the asset manifest first. Look at the assets you plan to use.

- Cues are spoken phrases (`at: "locked inside"`, optional ` ~2`, ` +0.4`), so pictures land on words. Put a graphic's key element on the word that names it, never before.
- Change the picture every 4 to 7 seconds; a graphic that builds may hold to 14. Mix film, stills, maps, data and paper. Never more than three stills in a row.
- The picture must be of the thing being said, or an honest neighbour of it. Wrong place or year is a defect. Label re-enactments and illustrative graphics on screen.
- Moves have a reason: push in for discovery, pull out for scale, drift for time. Alternate direction. Use `parallax` where there is clear depth, `photo` for portraits and documents.
- Before using a film excerpt, look at its first and last frame at the chosen `in` point: early films carry title cards, splices and damage. Before a move on a portrait, check the crop at both ends.
- After a line about wrongdoing, never cut to an identifiable person or group who might seem to be accused.
- Credit a stand-in with its true date and place ("Lower Broadway, 1902") whenever the narration is about another time.
- A graphic may not sit empty: start the shot just before its first element, and hold the finished state at least two seconds. A chart must include the data point that weakens the story as well as those that help it.
- One overlay at a time. Do not print what the narrator is saying word for word, except quotations and single key figures.
- Repeat one graphic motif (for example `chain`) at section breaks so viewers keep their place.
- Sound: one or two effects a scene, on a cut or a word. Let the biggest moment have near-silence before it. Change music only when the story turns.
- Check `./studio.sh timeline`, then `stills` for every scene with text, before rendering.
