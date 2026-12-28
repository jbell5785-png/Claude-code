---
name: storyboard
description: Design or revise the pictures, graphics, sound and music for a film in storyboard.yaml. Use after the script is voiced.
---
Read `docs/ARCHITECTURE.md` (shot and overlay reference) and the asset manifest first. Look at the assets you plan to use.

- Cues are spoken phrases (`at: "locked inside"`, optional ` ~2`, ` +0.4`), so pictures land on words. Put a graphic's key element on the word that names it, never before.
- Change the picture every 4 to 7 seconds; a graphic that builds may hold to 14. Mix film, stills, maps, data and paper. Never more than three stills in a row.
- The picture must be of the thing being said, or an honest neighbour of it. Wrong place or year is a defect. Label re-enactments and illustrative graphics on screen.
- Moves have a reason: push in for discovery, pull out for scale, drift for time. Alternate direction. Use `parallax` where there is clear depth, `photo` for portraits and documents.
- One overlay at a time. Do not print what the narrator is saying word for word, except quotations and single key figures.
- Repeat one graphic motif (for example `chain`) at section breaks so viewers keep their place.
- Sound: one or two effects a scene, on a cut or a word. Let the biggest moment have near-silence before it. Change music only when the story turns.
- Check `./studio.sh timeline`, then `stills` for every scene with text, before rendering.
