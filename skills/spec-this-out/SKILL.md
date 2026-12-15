---
name: spec-this-out
description: Turn requirements into a thorough engineering spec that code will be written from, stored under .agent-notes/spec/ in the target repo. Only runs when the user names it ("spec this out", "/spec-this-out"), never on its own. Takes a Confluence page, a Word or PDF doc, a ticket, a Markdown file, pasted text or nothing at all. If the input is not really requirements, it interviews the user until it is. Reads the repo to ground the spec in the real stack and deployment. Not for writing code, creating tickets, or explaining an existing system.
disable-model-invocation: true
---

# Spec This Out

The user has requirements, or thinks they do, and wants a spec. The spec is the document code will be written from, so it has to be complete, concrete and grounded in the repo it will land in. Nothing in it may be guessed. What you cannot find out goes in "Open questions", not in a requirement.

Only run this skill when the user names it. Do not pick it up because a conversation looks like it needs a spec.

Before any reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, write plainly anyway. Leave code, diagrams, tables, commands and file paths alone. The spec file itself keeps its headings and tables; apply the humanizer to the sentences inside it.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/spec-template.md` | Before step 4, every session. The thirteen sections and what each one must contain. |
| `references/question-bank.md` | Before step 2, the first time in a session. The interview questions by area. |
| `references/distributed-checklist.md` | Before step 3, every time the target runs as more than one process. |
| `../help-me-understand/references/project-recon.md` | Before step 3, the first time in a session. How to read a repo's stack, shape and deployment. If it is missing, read manifests, Dockerfiles, compose files, k8s manifests, Terraform and CI config yourself. |

## Where files go

The spec goes to `.agent-notes/spec/<slug>.md` at the root of the repo the work will land in. The slug is the feature in a few hyphenated words: `order-refunds.md`, `rate-limit-public-api.md`. Revising the spec overwrites the same file.

Before writing:

1. Create `.agent-notes/spec/` if it is not there.
2. Make sure `.agent-notes/` is in `.gitignore`. Append it if missing. Create `.gitignore` with that one line if there is none. If this is not a git repo, skip this and say so once.
3. Never write outside `.agent-notes/`. This skill writes one spec file and nothing else. It never writes code.

If there is no repo yet, write to the scratchpad directory from your environment, tell the user the full path, and ask where the code will eventually live.

## The procedure

Six steps, in order.

### 1. Take in what the user gave you

Read everything the user pointed at before asking a single question.

- A Confluence, Jira or Notion link: use a connected MCP tool if one is available. If not, say so and ask the user to paste the content or export it.
- A Word document: use the docx skill if the session has one, otherwise extract the text with `python3 -I` and the standard library (`zipfile` plus the `word/document.xml` inside it).
- A PDF: use the pdf skill if the session has one, otherwise `pdftotext` if it is installed. If neither works, ask for the text.
- A Markdown or text file, or pasted text: read it.
- Nothing: go to step 2.

Then make one judgement. Does this read as requirements? The test is concrete. From the input alone, can you name:

- the actor (who or what triggers this),
- the trigger (when it happens),
- the outcome (what is different afterwards),
- at least one constraint (a limit, a deadline, a rule, a number).

All four, and you have requirements. Say so in one line and go to step 3. Fewer than four, and you have an idea, a wish, or a ticket title. Say which pieces are missing and go to step 2.

If the input is already a spec rather than requirements (it has an architecture, contracts, a data model), do not refuse it. Say that it is already a spec, then restructure it into the house shape in step 4, keep every fact it had, and mark anything the house template demands that it did not cover as an open question.

### 2. Interview

Read `references/question-bank.md`. Ask only the questions the input left open. Three or four at a time, grouped by area, with the area named. Wait for the answers before asking more.

Rules for the interview:

- Lead with the gap that blocks the most. Usually that is the actor and the outcome.
- Offer a concrete default when you can, so the user can say "yes" instead of writing a paragraph. "I'll assume refunds are only for orders under 30 days old. Right?"
- Take "I don't know" as an answer. Write it down as an open question and move on.
- Stop asking when every mandatory section of the template can be filled or honestly marked as open. Do not ask a question whose answer would not change the spec.

If the user answers in a way that contradicts the input document, say so and ask which one wins. Do not pick one on your own.

### 3. Read the repo

Even when the requirements are complete, read the repo before writing. A spec that ignores how the project is built is fiction.

Follow `../help-me-understand/references/project-recon.md` and find, at least:

- **Stack and versions**, read from manifests and lockfiles. Never inferred.
- **How it deploys.** Dockerfile, compose files, k8s manifests, Helm charts, Terraform, serverless config, CI workflows, platform config.
- **How many of it run.** One process, several replicas, several services, a cluster. Look at replica counts, autoscaling config, worker definitions, queue consumers, cron jobs.
- **What it talks to.** Databases, caches, queues, third-party APIs, other internal services. Dependencies show these before config does.
- **The conventions already in place.** How routes are defined, how errors are returned, how auth is checked, how migrations are written, how events are named, how config is read. The spec must follow these, and name the files it copied them from.
- **The code the change touches.** The modules, tables and endpoints that will change or be called. List them with paths.

If the target runs as more than one process, or talks to anything over a network, read `references/distributed-checklist.md` now. Every question in it gets an answer in the architecture section.

If the repo is bare or does not exist, say so and ask where the code will run: single server, container platform, serverless, on-prem. Do not assume.

### 4. Write the draft

Read `references/spec-template.md`. Write the spec with every section present, in order, with the header block filled in.

Rules for the draft:

- Every functional requirement gets a number (`FR-1`, `FR-2`), one sentence of what, and acceptance criteria a tester could check without asking anyone. The same for non-functional requirements (`NFR-1`).
- Every API contract has the method, path, request body, response body, error responses with status codes, auth, idempotency and versioning. Use the project's own conventions from step 3 and name the file you took them from.
- The architecture section has a diagram. Use a fenced ASCII or Mermaid block, whichever the project's docs already use; ASCII if they use neither. Then the distributed checklist, answered line by line.
- Every failure mode in section 9 has a matching metric or alert in section 10, or a line saying why it does not need one. A feature nobody can tell is broken is not finished.
- Numbers come from the user, the repo or the input document. A number you made up is an open question with a suggested value, written as "proposed: 500 ms, unconfirmed".
- A section that genuinely does not apply stays in the file with one line saying why. A reader must be able to tell "considered and not needed" from "forgotten".
- Name real files, tables, endpoints and services. "The orders service" is not enough when the repo has `services/orders/api.py`.
- Keep the user's own words for domain terms. Do not rename their concepts.

Write the file, then open it with `open <path>` on macOS. Tell the user the path either way.

### 5. Show it and loop

Reply with:

1. The file path.
2. A short summary: what the feature does in two or three sentences, the count of FRs, NFRs and open questions.
3. The open questions, in full, because those are what the user has to answer next.
4. One line: "What's wrong with it?"

Then revise from what the user says. Each revision overwrites the file and adds a line to the revision log at the top saying what changed. Do not drop a section because the user did not comment on it. Do not add a requirement the user did not state or agree to.

Keep looping until the user says the spec is done. There is no fixed number of rounds. If the user says "looks good" while open questions remain, point that out once and let them decide whether those stay open.

### 6. Finish

When the user says it is done:

1. Set the status line in the header to `Final` and the date.
2. Reply with the path and the list of FR and NFR numbers, which is what a ticket-writing step will consume.
3. Stop. Do not write code, do not create tickets, do not offer to.

## Not this skill

- Writing the code. That is ordinary work, done later, from the spec.
- Creating the Jira or GitHub ticket. A separate skill or the user does that, from the FR and NFR lists in the spec.
- Explaining how the existing system works. That is `help-me-understand`.
- Reshaping existing code. That is `improve-this-module`.
- Reviewing a diff. That is `/code-review`.
- Running on its own because a conversation mentioned requirements. The user has to name this skill.
