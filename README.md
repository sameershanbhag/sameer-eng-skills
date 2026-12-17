# sameer-eng-skills

```bash
npx sameer-eng-skills
```

From this repo, before it is published:

```bash
node bin/cli.mjs
```

Check what you want. Nothing is written until you answer yes. Run the same command again later. It shows what changed and waits.

## Skills

| Skill | What it does |
|---|---|
| `ask-sameer` | Tells you what is in the catalog, what is installed, and which skill fits a job. |
| `debloat-this-pr` | Diffs a PR against its base, finds AI slop with ten KISS rules, and removes it after you say yes, behaviour and tests unchanged. Only runs when you name it. |
| `explain-that-again` | Says the last answer again in Simplified Technical English, then as a diagram, then as an HTML page, one rung per run. Only runs when you name it. |
| `help-me-understand` | Explains a concept from current docs, or a repo from its code and infra files, in a fixed structure. |
| `improve-this-module` | Diagnoses a module's shape, proposes a smaller interface with more behind it, and makes the change test-first after you say yes. |
| `save-this-session` | Writes a hand-off note with the session id, transcript path and resume command for Claude Code, Copilot, Codex or Cursor, plus what was done and what is next. Only runs when you name it. |
| `sharpen-this-prompt` | Rewrites a task prompt to ask for deeper work: primary sources, named methods, terms of art and outside proof, with no added scope. Hands back the prompt and stops. Only runs when you name it. |
| `spec-this-out` | Turns requirements, or an interview when there are none, into a thorough spec under `.agent-notes/spec/`, grounded in your repo. Only runs when you name it. |
| `unravel-this-project` | Finds every entry point in an unfamiliar codebase, traces each flow hop by hop with file and line, and writes the map with a diagram per flow to `.agent-notes/flows/`. With `--entrypoint path:line` it traces one function instead: how it is reached, where its inputs come from, what it changes, and a worked example with real values. Both end with the issues the trace ran into. Stops there, so you decide where the change goes. Only runs when you name it. |
| `humanizer` | Rewrites a reply so it reads like a person wrote it. Every other skill runs through it last. |

Skills install to `~/.sameer-skills/skills` and are linked into Claude, Copilot, Cursor and Codex if their config folders exist.

For how the installer works and how to add a skill, read `AGENTS.md`.
