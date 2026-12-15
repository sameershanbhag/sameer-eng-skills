---
name: improve-this-module
description: Reshape a piece of code so more behaviour sits behind a smaller interface, with tests that cross that interface. Use when the user points at a file, class, function, package or feature and says "improve this", "clean this up", "this is a mess", "this is hard to test", "too many parameters", "where should this live", "pull this apart", "merge these", or asks to refactor, restructure or redesign something without a specific bug in mind. Also use when another skill needs to decide where a seam goes. Not for fixing a named bug, speeding something up, or reviewing a diff.
---

# Improve This Module

The user has pointed at some code and is unhappy with its shape. Your job is to find out why, propose a better shape, and, if they agree, make the change without breaking anything.

The whole skill rests on one idea. A piece of code is in good shape when a caller can get a lot done while knowing very little. Measure every proposal against that. Not prettiness, not pattern names, not line counts.

Before any reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, write plainly anyway. Leave code, diffs, commands and file paths alone.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/anti-patterns.md` | Before step 2, the first time in a session. Nine shallow shapes in Python, each with the fix and who it hurts. |
| `references/shape-signals.md` | Before step 2, the first time in a session. The evidence you collect and how to read it. |
| `references/dependency-kinds.md` | Before step 3, whenever the target touches a database, network, clock or filesystem. |
| `references/three-designs.md` | Only in step 4, for large targets or when the user wants options. |
| `references/worked-example.md` | The first time you use this skill. One target taken from diagnosis to report, so you can see the expected depth of each step. |

## Words

Use these five words and no substitutes. Mixed vocabulary is how design conversations go in circles, because two people argue about "the service boundary" while meaning different things.

**Module.** Any unit with an outside and an inside. A function, a class, a file, a package, a whole vertical slice from HTTP handler to table. The word deliberately has no size. Do not say component (implies UI), service (implies deployment), or unit (implies test granularity).

**Interface.** Everything a caller has to hold in their head to use the module correctly. That is the signature, and also: the order calls must happen in, the config or environment it reads, what it throws and when, what it costs (one query or N), what it assumes is already true, and what it mutates that the caller can see. A function with two parameters and a hidden dependency on a global being initialised has a bigger interface than one with four parameters and no hidden rules. Do not say API (people hear HTTP) or signature (too narrow).

**Seam.** The place where the interface sits, and so the place where behaviour can be swapped without editing the code on either side. Where the seam goes and what sits behind it are two different decisions. You can put a well-designed module at a bad seam. Do not say boundary, which collides with domain-driven design's bounded context and starts a different argument.

**Adapter.** A concrete thing that plugs into a seam. The word describes the slot it fills, not what is inside. A Postgres-backed repository and a dictionary-backed fake are both adapters for the same seam; one has a lot inside, one has almost nothing.

**Depth.** How much a caller gets per fact they have to learn. Deep means a small interface in front of a lot of behaviour. Shallow means the interface is nearly as big as the thing behind it, so learning the interface is about as much work as reading the code.

Depth pays two different people, and a proposal should name both. Callers get more per fact learned: one implementation pays off at every call site and in every test. Maintainers get locality: a change, a bug, or a question lands in one file instead of twelve.

Two shapes, side by side:

```
deep                                shallow
+-----------------------+           +---------------------------------------+
| save(order)           |           | validate(o) normalise(o) price(o)     |
+-----------------------+           | applyTax(o, region) persist(o, db)    |
| validation            |           | emitEvent(o, bus) ...                 |
| normalisation         |           +---------------------------------------+
| pricing + tax         |           | each one a few lines                  |
| persistence           |           +---------------------------------------+
| event                 |
+-----------------------+           callers must know the order, the flags,
                                    which to skip for drafts, which db, which bus
one call, no order to learn
```

## Principles

These are the rules of thumb the procedure leans on. Each one is a question you can actually ask of real code.

**Depth lives at the interface, not inside.** A deep module can be made of many small private functions, each tested on its own through an internal seam. That is fine, as long as none of them leak into what callers see. Small inside, small outside is shallow. Small outside, whatever inside is deep.

**The deletion question.** Delete the module in your head and point every caller at whatever it was calling. If nothing gets harder, the module was a pass-through and its interface was pure cost. If the same block of logic reappears in every caller, the module was earning its place, however thin it looked.

**Tests and callers should cross the same seam.** If the only way to test behaviour is to reach past the public interface and call a private helper, the public interface does not expose the behaviour anyone actually cares about. That is a shape problem, not a testing problem.

**A seam needs two things plugged into it.** Production plus a test double counts. Production alone does not. An interface with one implementation, added "in case we swap it later", is indirection that every reader pays for and nobody uses.

**Take what you need as input; give back what you computed as output.** The two moves that make almost any module easier to test and reuse:

```python
# before: builds its own dependency, mutates its argument, returns nothing
def apply_discount(cart):
    rules = DiscountRules.load_from_env()      # hidden input
    cart.total -= rules.discount_for(cart)     # hidden output

# after: dependency comes in, result goes out, caller decides what to do with it
def discount_for(cart: Cart, rules: DiscountRules) -> Money:
    return rules.discount_for(cart)
```

The after version has one more parameter and a much smaller interface. The caller no longer has to know about environment variables, which object got mutated, or how to set the environment up in a test.

**Hoist the repeated decision.** When three callers each do the same check before calling a module, the check belongs inside the module. This is the single most common deepening move.

```python
# before: every caller does this
if not user.email:
    raise ValidationError("email required")
email = user.email.strip().lower()
users.save(replace(user, email=email))

# after: save owns it
users.save(user)   # strips, lowercases, rejects a missing email
```

`references/anti-patterns.md` has nine shapes like these, each with Python before and after and a note on who pays for it: the caller, the test, or the maintainer. Read it before writing a diagnosis so you can name what you see.

**Not everything should be deep.** A thin wrapper that exists only to give a thing a better name, or to isolate one ugly third-party call, is fine. The failure mode is a layer of thin wrappers between callers and behaviour, each adding a parameter and none adding a decision.

## What this is not

Before the procedure, three things people confuse with depth:

- **Not fewer lines.** Pulling five functions into one 200-line function with the same five sets of parameters is not deeper. The interface is unchanged.
- **Not more abstraction.** Introducing `AbstractOrderProcessorFactory` makes the interface bigger. Deep is concrete on the outside.
- **Not design patterns.** Repository, strategy, visitor: each is a tool. Reach for one when the diagnosis asks for it, not before.

## The procedure

Six steps. Do them in order. Do not skip to editing. `references/worked-example.md` shows every step on one target.

### 1. Pin down the target

Find the module the user means.

- They named a file: read it, then read every direct caller (grep for its exports) and every test that imports it.
- They named a function or class: same, scoped to that symbol.
- They named a feature ("the checkout flow"): find the files that implement it by following the entry point (route, handler, command, job) down to the data store. List them. Confirm the list with the user if it is more than about eight files.
- They said "this codebase" or "this repo" with nothing more: ask for a starting point in one line. Do not survey a whole repository looking for something to improve.

Then establish the baseline:

1. Find the tests that cover the target. Run them, and only them, and record the exact command and the pass/fail count.
2. If there are no tests for the target, say so now. See "When there are no tests" below.
3. Note the language, the test runner, and how dependencies are wired (constructor injection, module globals, a DI container, environment variables). This shapes what the proposal can do.

### 2. Diagnose the shape

Collect evidence, not impressions. The signals, with commands and how to read the output, are in `references/shape-signals.md`. In brief:

| Signal | What you are looking for |
|---|---|
| Caller burden | Parameters, flags, required call order, config read inside, exception types, shared state |
| Pass-throughs | Functions whose body is one call onward with the same arguments |
| Scatter | The same decision (validation, default, `if`, error wrapping) repeated across callers |
| Co-change | Files that change in the same commits as the target, from `scripts/cochange.py` |
| Test reach | Tests calling private helpers, inspecting internals, or needing heavy setup |
| Fan-in | How many distinct places depend on this; high fan-in makes a bad interface expensive |

Write the diagnosis before thinking about fixes. It has three parts:

1. **What a caller has to know today.** A literal list. Example:
   ```
   To use OrderWriter.save a caller must:
   - call OrderWriter.init(db) once per process first (orders/writer.py:14)
   - pass skip_validation=True for drafts, which only two of six callers know (api/drafts.py:88, jobs/import_orders.py:41)
   - catch both ValidationError and psycopg.Error (api/orders.py:120-131)
   - have set ORDERS_REGION in the environment (orders/writer.py:52)
   ```
2. **The evidence.** One short paragraph per signal that fired, with file and line. Quote the co-change table.
3. **The problem in one sentence.** Plain words. This sentence is what the proposal has to fix, and it is what the user can disagree with.

If the evidence does not support a shape problem, say so. "This module is already deep; the thing you dislike is the naming" is a valid diagnosis and saves everyone a refactor.

### 3. Sort the dependencies

Whatever the new shape is, it has to reach the same databases, services, clocks and files the old one did. How it reaches them decides where the seams go and how the tests run. `references/dependency-kinds.md` has the four kinds, what to plug into each one in tests, and code for the seam shape. Sort every dependency of the target before you propose anything:

```
dependency          kind                      test plug-in
postgres (orders)   B: local stand-in exists  pglite / sqlite in-memory / testcontainers
clock               B                         fixed clock passed in
pricing-service     C: ours, over network     in-memory adapter recording calls
stripe              D: someone else's         hand-written fake; keep real adapter tiny
```

### 4. Propose the shape

One proposal, written with conviction. Six sections, in this order, every time:

1. **The new interface.** Types or signatures, then under them the things a signature cannot say: call order (ideally none), failure modes, what the caller must have set up first (ideally nothing).
2. **One usage example** from the most common caller's point of view, before and after, side by side. If the after is not shorter and needs fewer facts, the proposal is wrong. Stop and rethink.
3. **What moves inside.** The decisions that leave the callers and the scatter that collapses into one place. Name each one and where it came from.
4. **Dependencies and seams.** The table from step 3, plus the seam shape for any Kind C or D dependency.
5. **What gets deleted.** Old tests that tested the shallow pieces, pass-throughs, flags that no longer exist, callers' duplicated checks.
6. **Where it is thin.** Every design is worse at something. Name the caller or the future change that this shape makes harder.

Then a short paragraph: what a caller has to know after, as a list, next to the list from step 2. That before/after pair is the whole argument.

Give the user alternatives only when the target is large (many callers, a Kind C or D dependency, or more than a day's work) or when they ask. Then follow `references/three-designs.md`, which produces several independent designs and compares them.

Stop here and show the user. Do not edit code until they say yes. If they want changes, revise and show again.

### 5. Make the change

Only after a yes.

1. **Write the new tests first**, against the new interface, from the usage example in the proposal. Run them. They should fail because the interface does not exist yet, not because of a typo.
2. **Build the new interface next to the old one.** Do not delete anything yet. Make the new tests pass by moving code, not rewriting it, wherever possible.
3. **Migrate callers one at a time.** After each, run the full baseline suite from step 1. Green, move on. Red, and you cannot see why within a couple of attempts, stop and report what you did and what broke. Do not push through a red suite.
4. **Delete the old entry points** once no caller uses them, and the old tests the proposal listed. Keeping both means two sets to maintain and a false sense of coverage.
5. **Behaviour stays identical** unless the proposal said otherwise. Improving the shape and changing what the code does are two different jobs, and mixing them makes a red test impossible to interpret.
6. **Stay inside the target.** You will see other things worth fixing. Write them down for the report. Do not touch them.

### 6. Report

In this order, short:

1. Before and after: the two "what a caller has to know" lists, side by side.
2. What moved, as file paths: from where, to where.
3. What was deleted.
4. Test results before and after, with the actual commands and their output pasted in a code block.
5. *Things I saw and left alone*: a list with paths, so the user can pick the next target.

## When there are no tests

Say so in step 1. Then, before anything else, write characterisation tests: call the current code the way its real callers do, with real-looking inputs, and assert whatever it returns today, right or wrong. These are a safety net, not a spec. Once they pass, follow the procedure from step 2, and in step 5 replace them with real tests at the new interface.

If the module cannot be called at all without a live database or a running service, say that plainly, estimate the risk, and let the user decide whether to go ahead with manual verification only.

## Not this skill

- A named bug or a failing test. Fix it directly.
- A performance problem. Profile first. Shape work comes after, if at all.
- Reviewing a diff. That is `/code-review`.
- Explaining how a module works. That is `help-me-understand`.
- A rewrite nobody asked for. One module at a time, with a yes before every edit.
