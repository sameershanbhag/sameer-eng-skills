---
name: debloat-this-pr
description: Strip AI slop out of a pull request with ten KISS rules. Pulls the PR, diffs it against its base branch, finds narrating comments, defensive checks against impossible states, single-use helpers, speculative options, reinvented helpers, log spam, verbose names, swallowed errors, tests that test nothing, and out-of-scope churn, then removes them after the user says yes, keeping behaviour and tests green. Only runs when the user names it ("debloat this PR", "/debloat-this-pr 42", "de-slop my PR"), never on its own. Not for finding bugs, reviewing design, or reshaping a module's interface.
disable-model-invocation: true
---

# Debloat This PR

The user has a pull request that an AI helped write, and it is bigger and noisier than the change it makes. You take out what does not earn its place, and leave the behaviour alone. The result is a smaller diff that does the same thing and that a reviewer can read in one sitting.

Only run this skill when the user names it. Do not pick it up because a diff looks long.

Before any reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, write plainly anyway. Leave code, diffs, commands and file paths alone.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/ten-rules.md` | Step 3, the first time in a session. The ten rules, how to tell slop from the real thing, and the fix for each. |
| `references/report-format.md` | Step 4, every time. The shape of the findings table and the final report. |

## The one rule above the ten

Behaviour does not change. Every edit this skill makes must leave the program doing what it did before the edit, for every input the code handles. A removal that would change behaviour is not a debloat. It goes in a separate "not slop, but worth a look" list for the user, and this skill does not apply it.

The same for tests: the suite that passed before must pass after. If the repo has no tests for the touched code, say so, and be more conservative.

## Where files go

The code edits land in the PR's own files on the PR's branch. Nothing else in the repo changes.

The findings report also goes to `.agent-notes/debloat/pr-<number>.md` so it survives the session. Create `.agent-notes/debloat/` if needed, make sure `.agent-notes/` is in `.gitignore` (append it, or create the file with that one line), and skip that step with one sentence if this is not a git repo.

This skill never commits, pushes, rebases, force-pushes or amends. It leaves the edits in the working tree and tells the user the commit command. If the user asks for a commit, make one commit, with a subject like "Remove slop from the retry change", no AI attribution trailer.

## The procedure

Six steps, in order. Step 4 is a stop. Nothing is edited before the user says yes.

### 1. Find the PR and its base

Run the helper from this skill folder:

```bash
sh scripts/pr-base.sh [<number> | <url> | <branch>]
```

With no argument it uses the current branch. It prints `key: value` lines: the PR number and title, the base branch, the head branch, the merge base commit, whether the head is checked out, and whether the working tree is clean.

Rules:

- If the working tree is dirty, stop and ask the user to commit or stash. Do not stash for them.
- If the head branch is not checked out, check it out. If the PR is from a fork, use `gh pr checkout <number>`.
- The diff is always against the merge base, never against the tip of the base branch:
  ```bash
  git diff <merge-base>...HEAD
  ```
  That way changes that landed on the base after the PR branched are not blamed on the PR.

### 2. Read the whole diff, then the files around it

Read the full diff once, end to end, before you judge anything. Then, for every file the PR touches, read enough of the file to know what was there before: the imports, the neighbouring functions, the existing helpers. Slop is relative to the codebase. A helper is only "reinvented" if the repo already had one, and you only know that by looking.

Run the scanner for cheap signals:

```bash
git diff <merge-base>...HEAD | python3 -I scripts/slop-scan.py -
```

It flags added lines that match known patterns, by rule number. It is a hint list, not a verdict. Every flag still needs your judgement, and most real findings come from reading, not from the scanner.

### 3. Judge every hunk against the ten rules

Read `references/ten-rules.md`. Go through the diff hunk by hunk, and for each one ask the question each rule poses. Record a finding only when you can name the rule, the lines, the fix, and why behaviour is unchanged.

Do not record a finding for:

- Style you merely dislike. The repo's existing style wins, even when the repo's style is verbose.
- Code the PR did not add or change. Pre-existing slop is out of scope. Mention it once at the end if it is bad, and leave it.
- Anything where you are not sure the fix is behaviour-preserving. That goes on the "worth a look" list instead.

### 4. Show the findings and stop

Read `references/report-format.md`. Reply with the findings table, the estimated line count before and after, the "worth a look" list, and one question: "Apply all of these, or tell me which numbers to skip?"

Write the same report to `.agent-notes/debloat/pr-<number>.md`.

Then wait. Do not edit anything until the user answers.

### 5. Apply the edits

Apply the findings the user approved, in file order. After each file, re-read the result once as a whole; removals leave orphans (an import nobody uses now, a blank line pair, a docstring for a parameter that is gone).

Then run what the repo runs:

- The test command, found from the repo's own scripts, CI config, Makefile or package manifest. Not a generic guess for the stack.
- The linter and formatter, if the repo has them configured.

If anything fails that passed before, revert the finding that broke it, note it in the report as "reverted", and carry on. Do not fix a test to make a removal stick; a test that fails is evidence the removal changed behaviour.

### 6. Report

Reply with the final report from `references/report-format.md`: what was applied, what was reverted, lines before and after, the test and lint output in short, and the commit command for the user to run. Then stop.

## Not this skill

- Finding bugs in the PR. That is `/code-review`.
- Cleaning up uncommitted changes in the current session. That is `/simplify`.
- Redesigning a module's interface. That is `improve-this-module`.
- Reviewing architecture or whether the change should exist. Say so if it strikes you, in one line, and move on.
- Committing or pushing on the user's behalf.
- Running on its own because a diff looked long. The user has to name this skill.
