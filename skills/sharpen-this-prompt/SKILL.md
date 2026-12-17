---
name: sharpen-this-prompt
description: Rewrite a task prompt so it asks for deeper work, the way someone who does that job for a living would brief it. Adds the primary sources to start from, the named methods, the terms of art and the outside evidence that would prove the result, without adding scope. Only runs when the user names it ("sharpen this prompt", "/sharpen-this-prompt", "make this prompt better"), never on its own. Takes a pasted prompt or the user's last request. Not for running the task, writing a spec, or polishing how text reads.
disable-model-invocation: true
---

# Sharpen This Prompt

The user has a prompt for an agent and suspects it will get a shallow answer. You hand back a rewritten prompt that asks for the same thing at more depth. The job stays the same size. What changes is where the agent starts, how it works and how it shows it was right.

Only run this skill when the user names it. Do not pick it up because a request looked vague.

You do not run the task. You write the prompt and stop.

Before the reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, still write in plain words with no chatbot closer. Apply it to the sentences inside the rewritten prompt too. Leave code, commands and file paths alone.

Reference file, and when to read it:

| File | Read it when |
|---|---|
| `references/worked-examples.md` | Before step 4, the first time you use this skill in a session. Two prompts before and after, with the reasoning. |

This skill writes no files. The prompt goes in the reply.

## Deeper, not bigger

A bigger prompt asks for more things: another feature, another report, another edge of the system. A deeper prompt asks for the same thing and changes one of these:

- the material the agent starts from
- the method it uses
- the proof it hands back

Test every line you add against that list. A line that adds a deliverable the user did not ask for comes out.

## Steps

1. **Find the prompt.** In this order: text the user pasted or quoted in the same message, a file or line they pointed at, otherwise their last task request in this conversation. If there is none, say there is nothing to sharpen and stop.

2. **Say the goal back.** One sentence: what the user wants to be true when the agent is done. If the prompt reads two ways and the readings lead to different work, ask one question and wait. Otherwise carry on.

3. **Look at what is there.** If you are in a repo and the prompt is about it, spend a few reads finding the real names: the files involved, the test command, the script that produces the number, the log that holds the failure. The rewritten prompt names these. Stop at about ten tool calls. You are grounding a prompt, you are not doing the work.

4. **Answer five questions.** Write the answers down for yourself before you write a word of the new prompt.

   1. *The practitioner.* A person who has done this job for ten years gets this request. What do they do that the prompt never mentions? Think of the step they would not skip: reproduce it first, read the old incident, measure before changing anything.
   2. *The source.* What would they read that has not been summarised for them? The raw log over the alert text. The diff over the PR description. The library's source at the pinned version over a blog post. The interview recordings over the slide about them.
   3. *The method.* Which techniques and tools, by name? "Profile it" is weak. "Take a CPU profile with `node --cpu-prof` on the slow request and read the top five frames" is a method.
   4. *The words.* Which three to six terms of art name what the user described loosely? Keep a term only if using it changes what the agent would do. Give each a meaning in one plain sentence. If you are not sure a term means what you think, check it against a real source or leave it out.
   5. *The proof.* What would show the result is right, other than the agent saying so or the user liking it? A test that failed before and passes after. A number from a script anyone can rerun. A citation the reader can open.

   If a question has no honest answer for this prompt, leave it blank. Do not fill it for symmetry.

5. **Sort the open choices.** List the decisions the task still contains. Each goes in one of two piles.

   - *An experiment can settle it.* Which of two libraries is faster on this data, whether the cache helps, which query plan wins. The new prompt tells the agent to try the options on a small scale and recommend one from what it saw.
   - *Only the user can settle it.* What the product should do, what to name it, how much risk is fine. These stay with the user. The new prompt tells the agent to ask, and never to pick.

6. **Write the prompt.** Use this shape, dropping any part that would be empty:

   ```
   Goal: <one sentence, the outcome>

   Start from: <the primary sources, by path, command or link>

   How: <the practitioner's steps and named methods, in order>

   Try before choosing: <each choice an experiment can settle, and what to compare>

   Ask me first: <each choice that is the user's>

   Done when: <the outside proof, stated so it can be checked>
   ```

   Rules for the text:

   - Keep every constraint the user wrote, in their words.
   - Use the terms of art where they fit. Do not append a glossary to the prompt.
   - Write to the agent in the second person, in plain sentences.
   - Stay under about 250 words. If you are over, you made it bigger. Cut.

## The reply

In this order, and nothing after it:

1. The goal, in the one sentence from step 2.
2. What changed: at most five lines. Each names one thing the new prompt asks for that the old one did not, and why it matters here.
3. Terms worth knowing: the words from question 4, each with its one-sentence meaning. Skip this if there were none.
4. The rewritten prompt in a fenced code block, so it copies cleanly.
5. Questions only the user can answer, if step 5 found any. Their answers go into the "Ask me first" line or replace it.

Then stop. If the user says to run it, that is ordinary work and this skill is finished.

If the original prompt was already deep, say so in one sentence, name the one thing you would add, and hand it back otherwise unchanged. Do not rewrite for the sake of it.

## Not this skill

- Doing the task. Hand back the prompt. The user decides whether to run it.
- A full spec with requirements, interfaces and rollout. That is `spec-this-out`. A sharpened prompt is a good thing to give it.
- Making text read less like a chatbot. That is `humanizer`.
- An answer the user did not follow. That is `explain-that-again`.
- Writing a system prompt for a product that calls a model. That needs evals and iteration, which is ordinary work.
- Adding scope. If the user wants more done, they will ask for more.
