# AGENTS.md

Read this before touching anything. It covers what the repo is, how the installer works, the house rules for prose, and the recipe for adding a skill. Keep it current when any of those change.

## What this is

A catalog of agent skills plus a small installer. `npx sameer-eng-skills` shows a checklist, the user ticks skills, and on yes the installer copies them into place. The skills are the product. The installer is plumbing.

Pure Node, no dependencies, no build step, no tests yet. `package.json` is `private: true` and the package is not on npm. From a checkout, run `node bin/cli.mjs`.

## Layout

```
catalog.json                      the list of skills; the installer and ask-sameer both read it
package.json                      name, bin, engines (node >= 18), no deps
bin/cli.mjs                       the interactive checklist (raw-mode TTY; prints a plain list when not a TTY)
bin/store.mjs                     catalog loading, hashing, agent detection, install
bin/mark.mjs                      the coloured wordmark
prototype/cli-demo.mjs            a look-and-feel demo that writes nothing; not shipped behaviour
skills/<name>/SKILL.md            one skill, frontmatter + instructions
skills/<name>/references/*.md     long material a skill reads on demand
skills/<name>/scripts/*           small helpers a skill runs (python3 or shell, stdlib only)
```

Skills so far:

- `ask-sameer`: answers what is in the catalog and what is installed. Reads its own copy of the catalog.
- `humanizer`: prose rules. Every other skill applies it as its last step.
- `help-me-understand`: explains a concept or a repo in a fixed five-section shape.
- `improve-this-module`: diagnoses and reshapes a module around a smaller interface, test-first.
- `debloat-this-pr`: strips AI slop out of a PR with ten KISS rules, behaviour unchanged. Manual only.
- `explain-that-again`: says the last answer again in Simplified Technical English, then a diagram, then an HTML page. Manual only.
- `save-this-session`: writes a hand-off note with the session id and the resume command. Manual only.
- `sharpen-this-prompt`: rewrites a task prompt to ask for deeper work without adding scope. Manual only.
- `spec-this-out`: turns requirements into a spec under `.agent-notes/spec/`. Manual only; the agent never picks it up by itself.
- `unravel-this-project`: maps every flow in an unfamiliar codebase from its entry point, with file and line per hop and a diagram per flow, under `.agent-notes/flows/`. `--entrypoint path:line` traces one function and its inputs instead. Both outputs end with the issues the trace crossed. Reads no other skill's references. Manual only.

## How the installer works

Read `bin/store.mjs` for detail. The short version:

- **Two catalogs that must be byte-identical.** `catalog.json` at the root and `skills/ask-sameer/references/catalog.json`. `loadCatalog()` throws if they differ. Every catalog edit is made to both.
- **Install root** is `~/.sameer-skills/` (override with `SAMEER_HOME`). Each skill is copied to `~/.sameer-skills/skills/<name>`, then symlinked (copied if symlink fails) into each detected agent: `~/.claude/skills`, `~/.copilot/skills`, `~/.cursor/skills`, `~/.agents/skills` for Codex. Detection is "does `~/.claude` (etc.) exist".
- **A failed install does not lose a skill.** `replaceDir()` builds the new copy or link under a dot-prefixed staging name beside the target, then swaps it in by rename, and puts the old one back if the swap fails or an earlier run was killed mid-swap. Keep every write to a skill folder going through it. State is written as soon as a skill's copy is on disk, before its links. A link that fails does not stop the others: the install finishes, then throws "Saved, but could not link ...", and the next run offers that skill again as "link into <agent>".
- **State** lives in `~/.sameer-skills/state.json`: version and a content hash per installed skill. `hashDir()` hashes every file in the folder, sorted, skipping `.DS_Store`. Any byte change in a skill folder changes its hash, so a re-run offers it as "update".
- **Classification** per skill: `new` (not on disk), `link into <agent>` (up to date, but a detected agent has no link to it), `update` (on disk, matches what we last wrote, differs from the package), `replaces your edits` (on disk, differs from what we last wrote), or `kept` (identical to the package). Only `choice` rows show as checkboxes.
- **Nothing is written** until the user presses `y` on the confirm screen. Keep it that way.
- `newerPackage()` pings the npm registry with a 1.2 second timeout to suggest `@latest`. It silently does nothing offline.

To sanity-check after changing a skill or the catalog, without a TTY:

```bash
node bin/cli.mjs </dev/null
```

It should print each changed skill with its note, or "Nothing to change." A thrown error here means the catalogs differ or a skill folder named in the catalog is missing.

## House rules for prose

All skill text, catalog text and READMEs follow `skills/humanizer/SKILL.md`. In particular:

- Plain verbs, short sentences, contractions allowed. No em dashes.
- No contrast-for-effect sentence shapes, no reflexive lists of three, no chatbot closers.
- No bold lead-ins or headings inside a reply the user reads as prose. Headings inside SKILL.md files are fine; they are instructions, not replies.
- Straight quotes.

Check a draft with `python3 skills/humanizer/scripts/check.py <file>`. On a SKILL.md or this file it will flag headings, bold and dividers; those are structure and are fine. Fix every vocabulary, sentence-shape and chatbot-residue flag.

Skill names are the sentence a user would say: `help-me-understand`, `improve-this-module`, `ask-sameer`. Verb first, hyphenated, lower case.

## Writing a new skill

1. **Name it** in the user's voice, as above. Check the name is not already a built-in or plugin skill in Claude Code, Cursor or Copilot, or it will collide at install time.

2. **Create the folder.**
   ```
   skills/<name>/SKILL.md
   skills/<name>/references/      only if there is long material; one topic per file
   skills/<name>/scripts/         only if the skill runs something; stdlib only, with --help
   ```

3. **Write the frontmatter.** Two keys, nothing else:
   ```yaml
   ---
   name: <name>                  # must equal the folder name
   description: <one paragraph>
   ---
   ```
   One exception. A skill the user must name, which the agent should never pick up on its own, adds `disable-model-invocation: true` as a third key. Claude Code honours it. Cursor and Copilot do not, so the description must also say "only runs when the user names it". `spec-this-out` is the example.
   The description is what makes the skill trigger, so it carries the work. Pattern used by every skill here: what it does in one sentence, then "Use when the user ..." with the literal phrases people say in quotes, then "Not for ..." naming the neighbours it should not steal from. Keep it under about 90 words.

4. **Write the body.** Conventions the existing skills share:
   - Open with the job in two or three sentences. Say what the user gets.
   - Include the humanizer hook, word for word from `help-me-understand`: read `../humanizer/SKILL.md` before the reply leaves, apply it to prose, leave code and paths alone, fall back to plain words if the file is missing.
   - Tell the skill which reference files to read and when ("read it the first time you use this skill in a session"). Do not inline a reference into SKILL.md; keep SKILL.md to what is needed on every run.
   - Give a fixed procedure or a fixed output shape. Numbered steps, in order, with explicit stop points where the user must say yes before anything is edited.
   - Say where any files it writes go. `help-me-understand` writes only under `.agent-notes/` in the target repo. Follow that or state your own rule.
   - End with a **Not this skill** section naming the neighbouring jobs and which skill or command handles them.
   - Reference paths relative to the skill folder: `references/x.md`, `scripts/x.py`, `../humanizer/SKILL.md`. The installed copy lives next to its siblings, so these resolve after install.

5. **Scripts**, if any: python3 with the standard library only, or POSIX shell. Take paths as arguments, print `--help`, exit non-zero with a one-line message on bad input. Run them with `python3 -I` when they read untrusted files. Make them executable.

6. **Register it.** Add an entry to both `catalog.json` and `skills/ask-sameer/references/catalog.json`, keeping skills in alphabetical order:
   ```json
   {
     "name": "<name>",
     "version": "0.1.0",
     "summary": "One line. What the user gets.",
     "when": "You ... (second person, the moment they would reach for it).",
     "notFor": "The neighbouring jobs this will refuse."
   }
   ```
   `summary`, `when` and `notFor` are shown by both the installer and `ask-sameer`, so write them for a user, not for yourself.

7. **Check.**
   ```bash
   diff catalog.json skills/ask-sameer/references/catalog.json   # must be silent
   node bin/cli.mjs </dev/null                                   # lists the new skill as "new"
   python3 skills/humanizer/scripts/check.py skills/<name>/SKILL.md   # ignore structure flags
   ```
   If the skill was adapted from someone else's, measure overlap before calling it done. An 8-word shingle comparison against the source is the bar; keep it well under 30%, and keep every explanation in your own words with your own examples.

8. **Bump versions** when changing an existing skill: its `version` in both catalogs. The content hash drives "update" detection regardless, but the version is what the user sees in state.json.

9. **Update README.md** before every commit, not just skill commits. Check the skills table, the install path and anything else the change touched. If nothing there changed, say so in your head and move on, but look.

10. **Commit** one skill per commit. Subject in the imperative, like "Add the improve-this-module skill." Body says what the skill does in two or three lines. No AI attribution trailers in this repo.

## Things not to do

- Do not edit one catalog without the other.
- Do not add npm dependencies to the installer. It runs through `npx` on a cold machine and must stay instant.
- Do not make a skill install, copy or write skill files itself. `ask-sameer` reads; the installer writes.
- Do not put per-run instructions in a reference file, or reference material in SKILL.md.
- Do not change `prototype/` expecting it to affect the real CLI. It is a mock.
