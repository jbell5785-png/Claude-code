---
name: find-topic
description: Find and rank film ideas for a channel. Use when asked for topics, ideas, or what to make next.
---
1. Read `channels/<channel>/channel.yaml` and `docs/research/` if present. Collect about 10 candidates.
2. Reject any idea that lacks one of: a surprising causal chain or mystery; one checkable primary or academic source for the central claim; archive film or stills you have actually opened; a promise that fits in a title of 60 characters.
3. Score out of 20 each: hook and chain, sources, visuals, gap on YouTube, safety and fit. Say plainly that scores are judgement.
4. For the top two, attack the central claim: who disagrees, and what does the popular version get wrong? A contested claim is fine if the film can say so.
5. Search YouTube titles by web search only. Do not scrape YouTube. View counts need a person or an API key; mark them "not checked".
6. Write `docs/research/topics-<date>.md` and recommend one, with the reason it might fail.
