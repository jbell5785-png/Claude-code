---
name: review-film
description: Quality-check a rendered film and record the result. Use before calling any film finished or after any re-render.
---
1. Run `./studio.sh qa <slug>`. FAIL blocks. Read each WARN and either fix it or explain it in `output/review.md`.
2. Start a `film-reviewer` agent on the finished file. Do not tell it what you think of the film.
3. Look yourself at a contact sheet and at full-size frames of every text card.
4. Fix facts and blockers, re-render from the changed step, and run QA again: the report is tied to the exact file by hash.
5. Write `output/review.md`: findings, what was fixed, what was left and why, and what nobody has checked. A machine cannot judge how the voice sounds; say that a person must listen before publishing.
