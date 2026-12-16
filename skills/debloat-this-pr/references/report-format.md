# Report format

Read this before step 4 and again before step 6.

## The findings report, step 4

Open with the PR number and title, then the line counts, then the table. No preamble.

```
PR #42: Add retry to the webhook sender
Diff now: +412 / -38 across 7 files. After these edits, about +140 / -38 across 5 files.

| # | Rule | Where | What | Fix | Behaviour |
|---|------|-------|------|-----|-----------|
| 1 | 1 | sender.py:12-18 | Docstring restates the signature | Delete | same |
| 2 | 3 | sender.py:40-52 | `_build_headers()` has one caller, 4 lines | Inline into `send()` | same |
| 3 | 8 | sender.py:77 | `except Exception: return None` hides a failed send | Remove the handler; `send()` raises | changes: callers see the exception |
| 4 | 9 | docs/RETRY_NOTES.md | 90-line narrative of this PR | Delete; one paragraph moves to the PR description | same |
...
```

Columns:

- `#` is the finding number the user will reply with.
- `Rule` is 1 to 10 from `ten-rules.md`.
- `Where` is `path:lines` in the head version.
- `What` is one clause, specific enough that the user can picture the lines without opening the file.
- `Fix` is the edit in a few words.
- `Behaviour` is `same`, or `changes:` followed by what a caller would notice. Rule 8 findings almost always say `changes:`.

Under the table:

- **Worth a look, not applied.** Things that are not slop by the ten rules but caught your eye: a likely bug, a design smell, pre-existing slop outside the diff. One line each. If empty, say "Nothing outside the ten rules."
- **Tests and lint.** The commands you found in the repo and will run after editing. If there are none for the touched code, say so here so the user can weigh the risk.

Close with one line: "Apply all of these, or tell me which numbers to skip?"

Write the whole thing to `.agent-notes/debloat/pr-<number>.md` as well.

## The final report, step 6

```
Applied 11 of 13. Skipped 3 (your call) and reverted 7 (test_sender::test_retry_limit failed after inlining; left as it was).

Lines: +412 / -38  ->  +151 / -38 across 5 files.

Tests: pytest, 212 passed. Lint: ruff, clean.

To commit:
  git add -A && git commit -m "Remove slop from the webhook retry change"
```

Then stop. Do not restate the table. Do not offer more work. If the user asked for the commit, make it and show the hash instead of the command.
