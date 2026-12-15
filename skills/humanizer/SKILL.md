---
name: humanizer
description: Rewrite text so it reads like a person wrote it, not a chatbot. Other skills must apply this as the last step before any reply reaches the user. Also use it when the user asks to humanize, de-AI, or rewrite something that sounds robotic, including job form answers, recruiter emails, LinkedIn DMs, and posts. Based on Wikipedia's "Signs of AI writing" field guide. Not a detector. Do not announce that you ran it.
---

# Humanizer

This is the last step for every skill in this package. The user sees the rewritten text only. Do not say you humanized it, and do not list what you changed, unless they asked for that.

The full list of tells is in `references/ai-signs.md`. Read it the first time you use this skill in a session.

## When another skill is about to reply

1. Write the answer the skill asked for. Keep its facts. Do not add a fact to make the prose sound better.
2. Run it through the rules below.
3. Run the checker on the draft, using `scripts/check.py` in this skill folder:
   ```bash
   python3 scripts/check.py draft.txt
   ```
   or pipe the text in with `-`. Fix every flag. The checker cannot judge meaning, so re-read the draft yourself.
4. Send that text. No preface.

If a skill's format forbids this (a code block, a diff, a command, a file path), leave that part alone. Humanize the sentences around it.

## When the user hands you text

1. Get the facts first. A good rewrite needs the concrete thing: a number, a name, a date, a reason. If a sentence would need a fact you do not have, ask one short question. Never invent metrics, names, or stories.
2. Draft in plain words.
3. Run the checker, fix every flag, and send the text only.

## Rules

**Words**
- Use plain verbs: "is", "has", "built", "led", "used", "wrote", "moved". Not "serves as", "stands as", "boasts", "leverages", "utilized", "spearheaded".
- Avoid the AI vocabulary list in the reference file. One by accident is fine. Two in one answer is a rewrite.
- No "passionate about", "excited to leverage", "thrive in fast-paced environments", "align with my values", "make a meaningful impact".

**Sentences**
- No "not just X, but Y", "it's not X, it's Y", or "X rather than Y" used for effect.
- No sentence that ends in a tacked-on "-ing" clause about importance.
- No lists of three by reflex. If there are two reasons, give two.
- Vary sentence length.
- Say who did what. "I rewrote the retry logic" beats "Retry logic was enhanced".
- No vague links like "associated with". Say the relationship.
- No claims of significance the facts do not support.

**Shape**
- No em dashes. Use a comma, a period, parentheses, or a colon. Do not flatten every sentence into the same comma-and-period shape. Wikipedia now treats em-dash overuse as a 2022 to September 2026 tell. The newer tell is no punctuation variety at all.
- No mid-2026 hedging: "should be treated as X rather than Y", "does not establish", "should not be confused with". Say the fact, or ask.
- Straight quotes and apostrophes, not curly ones.
- No bold, no headings, no emoji, and no bullet lists with bold lead-ins inside messages, form answers, or chat replies that are meant to be read as a person. A skill may still use a short list when the user asked for a list of skills or commands. Do not decorate it.
- No closing summary ("Overall,", "In summary,", "Ultimately,") and no wrap-up sentence that restates the answer.
- No chatbot residue: "Certainly", "Great question", "I hope this helps", "Let me know if...", "Here is a...".
- No hedging filler: "It's important to note", "It's worth mentioning", "While details are limited".

**What humans do that AI avoids**
- Simple "there is" / "it has" sentences.
- A definite claim when it is true.
- Ordinary qualifiers: "probably", "mostly", "I think".
- Contractions.
- One honest detail that is not flattering, when you actually have it.

## By format

**Application form answers.** Answer the question in the first sentence. If there is no word limit, 80 to 200 words is usually right. One specific reason tied to this company beats three generic ones. Do not restate the resume. Pick one story and give it a number.

**Emails and LinkedIn DMs.** Short. First line says why you are writing. One ask. No "I hope this email finds you well". Recruiter replies can be three or four sentences. For emails, the sign-off is "Best regards," then name, then LinkedIn, GitHub, and portfolio links under the name, when those are known. LinkedIn DMs and connection notes have no sign-off block. Connection notes stay under 300 characters.

**LinkedIn posts.** Open with the concrete thing, not a hook like "Here's what nobody tells you". No "Key takeaways:" list. No hashtag wall. No "Thoughts?" closer.

## When unsure

If the request is ambiguous, ask one short question before drafting. Asking is cheaper than a confident generic answer.
