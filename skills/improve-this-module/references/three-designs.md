# Three designs

For a large or risky target, one proposal is a guess. Produce several independently, compare them on the same three axes, and pick one. Use this only when the target is large (many callers, a Kind C or D dependency, more than a day's work) or when the user asks for options. For ordinary targets, one proposal in SKILL.md step 4 is right and this file is overhead.

## Why independent

A second design written after the first is a variation on the first. The value here comes from designs that did not see each other. Use sub-agents with fresh context, one per design, each given the same brief and a different lean. If sub-agents are unavailable, write each design to its own file in the scratchpad and do not read one back until all are written.

## 1. Write the brief

One brief, shared by every design, saved to a file so each sub-agent gets the identical text. It has six parts:

1. **The diagnosis** from SKILL.md step 2, verbatim: the caller-burden list, the evidence with file:line, and the one-sentence problem.
2. **The code.** Paths to the target files and the callers. Sub-agents read these themselves; do not paste whole files.
3. **Dependencies and kinds.** The table from step 3.
4. **Constraints.** Callers that cannot change and why. Behaviour that must be preserved, with the tests that pin it. Anything the user has ruled out ("no new services", "must stay synchronous").
5. **Vocabulary.** The five words from SKILL.md with their one-line meanings, so every design describes itself the same way. Plus the project's own names for these things, lifted from the code: if the codebase says `Repository` and `Gateway`, designs should too.
6. **Output shape.** The six sections from SKILL.md step 4, by name, so the designs are comparable.

Show the brief to the user and start the designs without waiting. They read while the sub-agents work.

## 2. Run the designs

Three at minimum, each with one lean. The prompt to each sub-agent is the brief plus one of these paragraphs, nothing else:

**Smallest surface.**
> Design the interface with the fewest possible entry points, one to three, and the fewest parameters each. Every decision that can move inside moves inside. If a caller's need would add an entry point, prefer making the common entry point handle it. Accept that unusual callers may have to do more work.

**Common case first.**
> Find the caller that is used most often (count call sites, weight by request volume if you can tell) and design so that caller needs exactly one call with no setup and no flags. Rarer callers may pay with an extra parameter or a second function. Say which callers get worse.

**Open for extension.**
> Design for the three most likely future changes named in the brief, so each could be added without editing the module's existing code. Expect a somewhat larger interface; justify every extra entry point by one of the three changes.

**Seam-led** (only when a Kind C or D dependency exists).
> Start from the remote dependency. Design the port first, in this module's terms, with the smallest set of operations the module needs. Then design the module around that port. Show both the production adapter and the in-memory one.

Each sub-agent returns the six proposal sections. Nothing else. No preamble, no ranking of itself against designs it has not seen.

## 3. Compare and pick

Present the designs one at a time so the user can absorb each. Then compare on three things only, in a table:

| | Smallest surface | Common case first | Open for extension |
|---|---|---|---|
| Facts a caller must know | 3 | 2 for `api/orders.py`, 5 for the import job | 6 |
| Where change lands: new region | one function | one function | new subclass, no edits |
| Where change lands: async notify | rewrite `place` | rewrite `place` | one new hook |
| Where change lands: second payment provider | new adapter | new adapter | new adapter |
| Seams, and do they pass two-things | 1, yes | 1, yes | 3, one has a single adapter |

Count, do not adjectivise. "Fewer facts" is an opinion; "3 versus 6" is a comparison.

Then pick. A few sentences: which one, why, and what it gives up. If one design's interface and another's seam placement combine well, propose the combination as the pick and say what it takes from each. The user asked for a recommendation, not a menu. Then continue at SKILL.md step 4, presenting the chosen design as the proposal and waiting for a yes before any edit.

## When the designs converge

If all three sub-agents come back with nearly the same interface, that is a result: the shape is well constrained and the user can trust it. Say so, pick it, and move on. Do not manufacture differences.
