---
name: explain-that-again
description: Re-explain something the AI just said that the user did not follow, climbing a ladder of formats until it lands. First a rewrite in Simplified Technical English (ASD-STE100, softened to about 80%), then a diagram, then a self-contained HTML page. Only runs when the user names it ("explain that again", "/explain-that-again", "I don't get it"), never on its own. Takes the last answer, a pasted snippet, or a line the user points at. Not for answering a new question, debugging, or writing code.
disable-model-invocation: true
---

# Explain That Again

The user read an answer and did not get it. You say the same thing again in a form that is easier to take in. The facts do not change. The form does. This follows Andrej Karpathy's ladder for understanding model output: controlled English first, a diagram if that is not enough, a web page if the diagram is not enough.

Only run this skill when the user names it. Do not pick it up because an answer looked dense.

Before any reply leaves you, read `../humanizer/SKILL.md` and apply it to the sentences around the explanation. The explanation itself is written in STE, which already forbids filler, closers and decoration. If the humanizer file is missing, write plainly anyway. Leave code, commands and file paths alone.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/ste-rules.md` | Before rung 1, the first time in a session. The STE rules this skill applies, the word list, and what "80%" relaxes. |
| `../help-me-understand/references/html-template.md` | Before rung 3, every time. The page structure and the inline SVG conventions. If it is missing, write a single HTML file with no network dependencies and an inline SVG. |

## What to re-explain

In this order:

1. Text the user pasted or quoted in the same message.
2. A line or section they pointed at ("the part about leases").
3. Otherwise, your own previous answer. The whole thing if it was short. If it was long, ask one question: which part lost them. Do not re-explain two screens of text in one go.

If there is no previous answer and nothing pasted, say there is nothing to re-explain and stop.

## Pick the rung

Each run on the same confusion goes one rung higher than the last. The user can jump straight to a rung by naming it: "as a diagram", "as a page", "in STE".

| Rung | Form | Where it goes |
|---|---|---|
| 1 | Prose in STE at about 80% | The reply |
| 2 | A diagram, with three or four STE sentences under it | The reply as ASCII if it fits in 60 columns and 25 lines; otherwise rung 3 |
| 3 | A self-contained HTML page with an inline SVG diagram, STE prose and a worked example | `.agent-notes/docs/<slug>.html` in the current repo, then opened |

Rung 4 in Karpathy's ladder is an explainer video. This skill does not make videos. If the user asks for one, say so and name the tool or skill in the session that does, if there is one.

## Rung 1: STE prose

Read `references/ste-rules.md`. Then rewrite.

- Keep every fact from the original. Add none. If you notice the original was wrong, say so in one plain sentence first, then explain the correct thing. Do not make a wrong answer clearer.
- One topic per paragraph, at most six sentences per paragraph.
- Descriptive sentences under 25 words. Instructions under 20, one instruction per sentence.
- Active voice. Simple present, past or future. No -ing verb forms except inside a technical name.
- Approved words from the list, one meaning each. Keep the user's own technical names, in the form they used.
- Keep "the", "a" and "this". STE forbids dropping them.
- Use a vertical list when the text has more than three parallel items. Otherwise prose.
- Define a term the first time it appears, in one sentence, if the user's confusion was the term.

The 80% rule: a technical word that has no approved equivalent stays, and you may use "can" and "may" for permission and possibility. That is the whole relaxation. Do not relax the sentence limits or the voice rule.

Aim for under 150 words. Go longer only if the subject has more than one moving part, and then use a list.

Close with one short line telling the user the next rung exists: "Still unclear? Run this again and you get a diagram."

## Rung 2: diagram

Draw what the prose described. The diagram shows the parts and what moves between them, in the order it moves. Label every box and every arrow. Number the arrows if there is an order.

Under the diagram, three or four STE sentences that walk one path through it. No other prose.

If the picture needs more than about 60 columns or 25 lines of ASCII, or needs colour to be legible, skip to rung 3 and say so.

Close with: "Still unclear? Run this again and you get a page you can click around."

## Rung 3: HTML page

Read `../help-me-understand/references/html-template.md`. Write one file under `.agent-notes/docs/` in the current repo, named for the subject: `raft-leases.html`. Re-running for the same subject overwrites the same file.

Before writing:

1. Create `.agent-notes/docs/` if it is not there.
2. Make sure `.agent-notes/` is in `.gitignore`. Append it if missing. Create `.gitignore` with that one line if there is none. If this is not a git repo, skip this and say so once.
3. Never write outside `.agent-notes/`.

If the working directory is not inside a repo, write to the scratchpad directory from your environment and tell the user the full path.

The page has, in order: the STE prose from rung 1, the diagram as inline SVG, one worked example with real values stepping through the diagram, and a short glossary of the terms the user tripped on. No network dependencies, no CDN, no external fonts. Interaction is allowed and welcome when it helps: a step-through of the arrows, a toggle between two states. Keep it to what makes the idea land.

Open it with `open <path>` on macOS. Reply with the path and nothing else about the content.

## Not this skill

- Answering a new question. That is ordinary work, or `help-me-understand` when the user wants the fixed five-section shape.
- Explaining a repo. That is `help-me-understand` in project mode.
- Debugging a failure or changing code. This skill writes only under `.agent-notes/`.
- Making the answer shorter without making it clearer. Short and dense is the problem the user came with.
- Running on its own because a reply was long. The user has to name this skill.
