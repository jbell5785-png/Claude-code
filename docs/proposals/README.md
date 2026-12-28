# Waiting for a person's decision

`publish-gate.patch` makes the publishing gate stricter. It was written by a separate code review and tested against a stand-in for YouTube, never the real service. It is not applied, because this project's rules say an agent never changes those gates, even to tighten them.

What it changes in `studio/publish.py`:
- An upload needs a full QA **PASS**. Today an incomplete report (`qa --fast`) is accepted.
- The upload is always private and can never carry a timed release. Today a hand-edited metadata file could include one.
- The approval must also name the exact title and description (`metadata_sha256` in `approval.yaml`, a new line for you to fill in).
- Publishing counts as enabled only if the setting is a real `true`, not the text "false".

To accept: `git apply docs/proposals/publish-gate.patch`, then run the tests. **Do this before publishing is ever switched on.**
