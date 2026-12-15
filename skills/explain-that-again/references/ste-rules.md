# ASD-STE100 for explanations

ASD-STE100 is Simplified Technical English. AECMA started it in 1979 so that aircraft maintenance manuals could be read by mechanics whose first language was not English. ASD owns it now, it is a free download from asd-ste100.org, and defence, rail and other industries use it too. Karpathy's observation is that model output written to this spec is easier to read than the model's default register. Read this file the first time you use `explain-that-again` in a session.

The spec has two parts. Part 1 is the writing rules, nine sections. Part 2 is a dictionary of about 900 approved words, each with one part of speech and one meaning, plus the unapproved words with their approved replacement. This file is the short version of both.

## Limits

| Thing | Limit |
|---|---|
| Procedural sentence (an instruction) | 20 words |
| Descriptive sentence | 25 words |
| Descriptive paragraph | 6 sentences |
| Noun cluster (nouns stacked before the head noun) | 3 words |
| Instructions in one sentence | 1, unless two actions happen at the same time |

## Rules that matter most for explanations

1. Use the same word for the same thing every time. Do not vary for style.
2. Use an approved word only in its approved meaning and part of speech. "Close" is a verb. It is never an adjective meaning "near". "Test" is a verb, not a noun.
3. Keep the articles. "Close the valve", not "Close valve".
4. Active voice in instructions, always. Descriptive text may use the passive only when the actor is unknown or does not matter.
5. Verb forms: command, simple present, simple past, simple future, infinitive, and the past participle used as an adjective. Not the -ing form (except inside a technical name like "landing gear"), not the perfect tenses, not "must be done" passives in procedures.
6. One topic per paragraph. Start the paragraph with the topic sentence.
7. One instruction per sentence.
8. Vertical lists for complex text, one item per line.
9. A warning or caution starts with a clear, simple command, then gives the risk. "WARNING: Do not touch the brake unit until it is cool. Hot parts can cause injury." WARNING is for injury, CAUTION is for damage.
10. Say what to do, not what not to think. "Make sure that the reservoir is full before you start" instead of "It is imperative that the operator ensures the reservoir is replenished prior to commencing operation".

## Words

Approved words are shown in upper case in the spec. Common unapproved words and the replacement:

| Not approved | Use |
|---|---|
| commence | START |
| ensure | MAKE SURE THAT |
| prior to | BEFORE |
| replenish | FILL |
| utilize | USE |
| approximately | ABOUT |
| in order to | TO |
| close (adjective) | NEAR |
| subsequently | THEN, AFTER |
| terminate | STOP |
| sufficient | ENOUGH |
| perform | DO |
| indicate | SHOW |
| require | NEED, MUST |
| additional | MORE |
| obtain | GET |
| assist | HELP |
| attempt | TRY |
| demonstrate | SHOW |
| modify | CHANGE |
| verify | MAKE SURE, CHECK |
| occur | happen is not approved either; rewrite as what the thing does |
| facilitate | rewrite; say what helps and how |
| via | THROUGH |
| whilst | WHILE, DURING |

A technical name (a part, a protocol, a command, a field) keeps its real name even if the words in it are not approved. "Raft leader lease" stays "Raft leader lease".

## What "80% of the way" means here

Karpathy softens the spec because it is strict. For this skill the relaxation is exactly two things:

- A technical word with no approved equivalent stays as it is. You do not rename "idempotent" or "consensus".
- "can" and "may" are allowed for ability and possibility. The full spec limits them.

Everything else holds: the sentence limits, active voice, one topic per paragraph, one meaning per word, no -ing forms, articles kept.

## Before and after

Not STE:

> It is imperative that the operator ensures the hydraulic reservoir is replenished prior to commencing operation.

STE, 13 words:

> Make sure that the hydraulic reservoir is full before you start the operation.

Not STE, a model explaining a cache:

> Leveraging a write-through strategy ensures consistency by synchronously propagating mutations to the backing store, albeit at the cost of increased write latency.

STE:

> A write-through cache writes each change to the cache and to the database at the same time. The two always agree. Each write is slower because it waits for the database.
