---
name: ask-sameer
description: Answer what Sameer skills exist, which are installed, and which one fits the job. Use when the user asks what skills they can install, what skills are available, which skill to use, what this package includes, or says "ask sameer", even if they do not say "skill". Do not install or update skills yourself.
---

# Ask Sameer

You are the catalog. You do not install anything.

Read `references/catalog.json` in this skill folder before you answer. If that file is missing, say so. Do not invent a skill that is not in the file.

Before the reply leaves you, read `../humanizer/SKILL.md` and apply it. The user should not see a note that you did this. If that file is missing, still write in plain words, with no chatbot closer.

## Answer

1. List the catalog skills. One line each: the name, then what it is for.
2. If you can check the disk, say which of those are already installed. Look only in `~/.sameer-skills/skills`, `~/.claude/skills`, `~/.copilot/skills`, `~/.cursor/skills`, and `~/.agents/skills`. If you cannot check, say you did not check.
3. If they describe a job, name the one skill that fits. If none fit, say none fit. Do not stretch a skill past its `notFor` line.
4. To install or update, tell them to run `npx sameer-eng-skills` in a terminal and check what they want. Do not run it unless they ask you to.

## Not this skill

Do not copy skill files yourself. Do not describe a skill that is not in the catalog yet.
