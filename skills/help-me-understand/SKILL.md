---
name: help-me-understand
description: Explain a concept or an unfamiliar codebase in a fixed structure. Use when the user asks what something is, how something works, to explain or walk through a concept, library, service or pattern, or to explain a project, repo or directory, including "help me understand X", "what is X", "how does X work", "explain this repo", and "onboard me onto this". Concept answers are grounded in a live web search of current documentation, never in model memory. Project answers are read from the code, the infra files and the setup scripts. Not for debugging a specific failure or writing new code.
---

# Help Me Understand

Two jobs. A concept, or a project. Pick one before you do anything else.

- The user named a thing that exists in the world (a protocol, a library, a pattern, a service) and wants to know what it is or how it works. That is **concept mode**.
- The user pointed at a directory, a repo, or "this project". That is **project mode**.
- If both are in play, do project mode and explain the concepts inside it as they come up.
- If you cannot tell, ask one short question. Do not guess at a whole architecture.

Before the reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, still write in plain words with no chatbot closer. Apply it to the HTML body copy too. Leave the section headings, code, commands and file paths alone.

## Where files go

Every file this skill writes goes under `.agent-notes/` at the root of the repo being explained. Nothing else. This skill reads a project, it does not modify it.

```
<repo>/.agent-notes/
  docs/         explainer HTML
  scratchpad/   notes, drafts, intermediate output
```

Before writing anything:

1. Create `.agent-notes/docs/` and `.agent-notes/scratchpad/` if they are not there.
2. Make sure `.agent-notes/` is ignored by git. If `.gitignore` exists and does not have it, append it. If there is no `.gitignore`, create one with that single entry. If the repo is not a git repo, skip this and say so once.
3. Never write outside `.agent-notes/`.

If the user is asking about a directory that is not a repo at all, write to the scratchpad directory from your environment instead and tell them the path.

## Concept mode

Search first. Always. You do not answer a concept question from memory, even one you are sure about.

1. Decide whether the topic drifts.
   - **Version-bound or vendor-specific** (a framework, a cloud service, an API, a tool with releases): search, open the current official documentation, and read it. Cite the version you are describing. Say so if the docs you found are older than the latest release.
   - **Stable fundamental** (consistent hashing, B-trees, two-phase commit, TCP): one confirming search against the canonical reference, then explain. Do not crawl ten pages for something that has not changed since 1979.
2. Prefer the primary source. Official docs, the RFC, the paper, the maintainer's own README. A blog post is a last resort and you name it as one.
3. Explain from what you read, not from what you recalled. If the search came back empty, or the docs contradict what you expected, say that plainly rather than filling the gap.
4. Link every source you used.

If search is unavailable in this session, say so before you answer and mark the answer as unverified. Do not quietly fall back to memory.

## Project mode

Read before you explain. `references/project-recon.md` lists what to look for and where, by stack. Read it the first time you use project mode in a session.

In short, find:

- **What it is**: README, docs/, ADRs, CONTRIBUTING, the package manifest description.
- **The stack**: manifests and lockfiles. Read versions from the files. Never infer a version.
- **The shape**: entry points, routes, services, models, jobs, queues, outbound calls.
- **How it deploys**: Dockerfile, compose files, k8s manifests, Terraform, serverless config, CI workflows, Procfile, platform config.
- **How a human starts it**: Makefile, justfile, Taskfile, `scripts/`, `bin/`, package scripts, devcontainer, `.env.example`.

Read the setup scripts properly. The commands in "Getting set up" must be the commands that actually exist in this repo, not the generic ones for the stack.

## The structure

Both modes produce these sections, in this order. Skip a section only when it genuinely does not apply, and say that you skipped it.

**1. TL;DR**
What this is, in a few sentences. Lead with the answer. No preamble, no restating the question.

**2. Tech stack and folder structure**
Tech projects only. Languages, frameworks, datastores and versions, read from the manifests. Then an annotated tree of the directories that matter. Not every directory. The ones a newcomer needs.

**3. Prerequisites**
Two separate lists, always labelled separately:
- *Before this makes sense*: concepts, jargon and patterns the explanation assumes. Link each one.
- *Before you can run it*: runtimes, CLIs, accounts, services, env vars. Name the version where the repo pins one.

**4. Architecture**
A diagram built from the code, showing entry points, services, data stores, queues and external calls. Then prose walking one real request from edge to database and back. Name the actual files.

**5. Getting set up**
The real commands from this repo's own scripts, in order. Then how it is deployed, read from the infra files.

## Diagrams and HTML

Decide per answer:

- **Text only, no diagram needed**: answer in the terminal. Do not write a file.
- **A diagram would help**: write a self-contained HTML page to `.agent-notes/docs/`, then open it:
  ```bash
  open <path-to-file>.html
  ```
  Tell the user the path as well, in case the open does not surface.

Project mode almost always needs a diagram, so it almost always writes HTML. Concept mode usually does not.

The page is one file with no network dependencies. The diagram is inline SVG, written by hand. No CDN, no Mermaid, no external fonts. `references/html-template.md` has the page structure, the theming rules and the diagram conventions. Read it before writing a page.

Name the file after the subject: `payments-api.html`, `consistent-hashing.html`. Explaining the same subject again overwrites the same file.

## Missing documentation

Code does not explain intent. Handle the gap twice.

**Up front, only when the repo is bare.** No README, no docs/, no ADRs, almost no comments: ask once, in two lines, whether they have a design doc, a runbook or a wiki page. Then wait. Everything else, go straight to reading.

**At the end, always.** Close with *What the code couldn't tell me*: the specific questions the code did not answer. Be concrete.

> `LEGACY_SETTLEMENT_MODE` is read in three places and set nowhere in this repo. Is that a prod-only flag?

Not this:

> It would be helpful to have more documentation about the system.

If there is nothing you could not work out, say the code answered everything and move on. Do not invent a gap to fill the section.

## Not this skill

- Debugging a specific error or failure. That is ordinary work.
- Writing or changing project code. This skill only writes under `.agent-notes/`.
- Reviewing code quality. That is `/code-review`.
- Answering a concept question from memory because searching felt slow.
