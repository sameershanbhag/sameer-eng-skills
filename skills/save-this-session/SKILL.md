---
name: save-this-session
description: Write a hand-off note for the session that is ending, with the agent's session id, the transcript path on disk and the exact command to resume it, plus what was done, what was decided and what is next. Stored under .agent-notes/sessions/ in the repo you were working in. Only runs when the user names it ("save this session", "/save-this-session"), never on its own. Not for writing code, summarising someone else's session, or exporting a transcript.
disable-model-invocation: true
---

# Save This Session

The user is done for now and wants to come back later without losing the thread. You write one Markdown note that says which agent this was, how to reopen the exact session from its local store, and what state the work is in. The note is for a future session, human or agent, that has none of this context.

Only run this skill when the user names it. Do not pick it up because a conversation seems to be winding down.

Before any reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, write plainly anyway. Leave code, commands, tables and file paths alone. The note keeps its headings and its header table; apply the humanizer to the sentences inside it.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/agent-stores.md` | Step 1, the first time in a session, and any time `scripts/find-session.sh` cannot identify the session. Where Claude Code, Copilot, Codex and Cursor keep sessions, how to find the current id, and the resume command for each. |

## Where files go

```
<repo>/.agent-notes/sessions/
  <YYYY-MM-DD>-<slug>.md     one note per session
  log.md                     one line per note, newest last
```

The repo is the one the session's working directory is in. The slug is the session in a few hyphenated words: `2026-12-14-add-installer-hashing.md`. Running the skill twice in one session overwrites the same file and does not add a second log line.

Before writing:

1. Create `.agent-notes/sessions/` if it is not there.
2. Make sure `.agent-notes/` is in `.gitignore`. Append it if missing. Create `.gitignore` with that one line if there is none. If this is not a git repo, skip this and say so once.
3. Never write outside `.agent-notes/`. This skill writes the note and the log line and nothing else. It never touches code, never commits, never stashes.

If the working directory is not inside a repo, write to the scratchpad directory from your environment and tell the user the full path.

## The procedure

Four steps, in order.

### 1. Find the session

Run the helper from this skill folder, passing the working directory:

```bash
sh scripts/find-session.sh "$PWD"
```

It prints `key: value` lines: the agent, the session id, the transcript path, the resume command, and a `confidence` line. `confidence: exact` means it read the id from this process's own environment. `confidence: newest` means it picked the most recently updated session for this directory, which is almost always right but is a guess.

If it prints `agent: unknown`, read `references/agent-stores.md` and look by hand. If you still cannot find an id, write `unknown` in the note and say in the reply what you looked at. Never make up a session id or a resume command.

Also collect, from the shell:

- `git rev-parse --abbrev-ref HEAD` and `git rev-parse --short HEAD`.
- `git status --short`, so the note says what is uncommitted.
- `git log --oneline -10`, and from the conversation, which of those commits this session made.

### 2. Gather what happened

From the conversation you are in, not from the transcript file, write down:

- What the user asked for, in their words where you can.
- What got done. Files created or changed, commits made, commands that were run and mattered.
- Decisions the user made, and why, when the why was said.
- What was tried and dropped.
- Where it stopped. The next concrete step, as a sentence someone could act on.
- Open questions the user still has to answer.

Be specific. "Added hashing to the installer" is weaker than "`bin/store.mjs` now hashes every file in a skill folder, sorted, skipping `.DS_Store`".

### 3. Write the note

Use this shape. Every heading stays, even when its body is one line saying there is nothing.

```markdown
# <Title in a few words>

| | |
|---|---|
| Date | 2026-12-14 |
| Agent | Claude Code 2.1.347 (VS Code) |
| Session id | c46d2544-0db0-43cb-97c0-f07fe06cfbfb |
| Working directory | /Users/you/project |
| Branch | main at 2994617, 2 uncommitted files |
| Transcript | ~/.claude/projects/-Users-you-project/c46d2544-....jsonl |
| Resume | `cd /Users/you/project && claude --resume c46d2544-0db0-43cb-97c0-f07fe06cfbfb` |
| Id confidence | exact |

## What this session was about

## What got done

## Decisions

## Tried and dropped

## Where it stopped, and the next step

## Open questions
```

The resume command must be the full command, with the `cd`, so it can be pasted into a fresh terminal. Where the agent was a VS Code or IDE session rather than a terminal one, say so in the Agent row and give both the IDE route and the CLI command from the reference file.

Then append one line to `log.md`, creating it with a header if missing:

```
| 2026-12-14 | Claude Code | add-installer-hashing | `claude --resume c46d2544-...` | 2026-12-14-add-installer-hashing.md |
```

### 4. Reply

Reply with:

1. The note's path.
2. The resume command on its own line, in a code block.
3. One line on confidence if the id was `newest` rather than `exact`, saying what to check.

Then stop. Do not summarise the note back, do not offer more work.

## Not this skill

- Explaining a concept or a repo. That is `help-me-understand`.
- Writing a spec. That is `spec-this-out`.
- Committing or stashing the work. The user does that, or asks for it separately. This skill records the state, it does not change it.
- Exporting or pretty-printing the transcript. The transcript stays where the agent put it; the note only points at it.
- Running on its own because the conversation went quiet. The user has to name this skill.
