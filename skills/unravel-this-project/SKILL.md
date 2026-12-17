---
name: unravel-this-project
description: Map every flow in an unfamiliar codebase from its entry point and write it to .agent-notes/flows/, one section and one diagram per flow, with file:line for every hop. With "--entrypoint path:line" it traces one function instead: how it is reached, where its inputs come from, what it changes, and a worked example with real values. Only runs when the user names it ("unravel this project", "/unravel-this-project"), never on its own. It reads the code, writes the map and stops. Not for explaining what a project is or how to set it up, fixing a bug, or changing code.
disable-model-invocation: true
---

# Unravel This Project

The code is new to you and to the user, and a change is coming. Before anyone touches it, you find every place where control enters the code, follow each one to where it ends, and write that down as a map: a section per flow, each with its hops as `file:line` and a diagram. The user reads the map, tells you what is missing, and decides where the change goes. You do not propose the change.

Only run this skill when the user names it. Do not pick it up because a repo looks unfamiliar.

Before the reply leaves you, read `../humanizer/SKILL.md` and apply it to the prose. If that file is missing, still write in plain words with no chatbot closer. Apply it to the sentences inside the map too. Leave code, commands, file paths, tables and diagram blocks alone.

Reference files, and when to read them:

| File | Read it when |
|---|---|
| `references/entry-points.md` | Before step 2, the first time in a session. Where each kind of entry point is declared, by stack, and how to prove the list is complete. |
| `references/map-format.md` | Before step 5, every session. The exact layout of the map, the hop table and the diagram vocabulary. |
| `references/function-format.md` | Before step E6, every session that uses `--entrypoint`. The layout of a single-function trace. Read `map-format.md` first. |

Everything this skill needs is in its own folder. Do not read another skill's references.

## Where files go

The whole-project map is one file: `.agent-notes/flows/flows.md` at the root of the repo being mapped. Mapping the same repo again overwrites it. A function traced with `--entrypoint` gets its own file beside it: `.agent-notes/flows/<function>.md`.

Before writing:

1. Create `.agent-notes/flows/` if it is not there.
2. Make sure `.agent-notes/` is in `.gitignore`. Append it if missing. Create `.gitignore` with that one line if there is none. If this is not a git repo, skip this and say so once.
3. Never write anywhere else. This skill does not edit project code, config or tests, and it does not add logging to see what runs.

If the directory is not a repo at all, write to the scratchpad directory from your environment and tell the user the full path.

## Words used here

- An **entry point** is a place where control enters the code from outside: a route, a CLI command, a start script, a scheduled job, a queue consumer, an interrupt handler.
- A **flow** is everything that runs from one entry point until it returns, exits or hands off.
- A **hop** is one call in a flow that is worth a line: it decides something, changes data, crosses a module, or touches the outside.
- A **side effect** is a write that outlasts the call: a row, a file, a request to another service, a message on a queue, a pin on a board. Reading is not a side effect. What a program prints or returns is its result and goes under "Ends with".

## Two modes

- Named with nothing else: map the whole project. Follow "The procedure".
- Named with `--entrypoint <path>:<line>`: trace the one function at that line. Follow "One function" further down. The word is the user's flag name. The function need not be an entry point in the sense used above.

## The procedure

Seven steps, in order.

### 1. Find the edges of the job

Check whether this is one project or several: a workspace file, or several manifests that each build their own program. If it is several, list them and ask which one to map. Wait for the answer. One program with helper scripts beside it is one project, and each script is an entry point.

Note the commit you are reading (`git rev-parse --short HEAD`) and whether the tree is dirty. Untracked files count as dirty. You trace the files as they are on disk, and the map says so.

List the files a person wrote with `git ls-files --cached --others --exclude-standard`, not `ls -R`. Generated, vendored and third-party code is out of scope: a flow stops at that boundary and says what it called.

### 2. List every entry point

Read `references/entry-points.md`. Build the inventory from manifests, process files and framework registrations. The README is not a source. It lists the flows somebody remembered.

For each entry point record: what triggers it, the kind, and where it starts. The start is the first line that does this flow's work. For a handler that is the line its definition begins on. For a script it is the first statement after the imports and definitions, which is often the call to `main`.

If nothing in the code starts an entry point and a document tells a person or an agent to run it, name that document and line in the trigger.

Then prove the list. For each kind you found, keep the command that found it and the count it returned. The map carries these under "How this inventory was built", so anyone can rerun them and compare.

If there are more than about fifteen entry points, stop here. Show the inventory and ask which ones to trace first. The rest stay in the inventory marked `no` under Traced. Do not drop them and do not trace a sample without saying so.

### 3. Trace each flow

Start at the entry line and read forward. At each call into project code, open the definition and keep reading. Write a hop when the code:

- branches in a way that changes where the flow goes next, including early returns and thrown errors,
- calls into another module, class or service,
- reads config or an environment variable that steers the flow,
- causes a side effect.

Skip formatters, getters and other helpers that do none of these.

Things that run without being called from the handler still belong to the flow. Find them from where they are registered: middleware, decorators, interceptors, lifecycle hooks, signal handlers, dependency injection.

Two more cases have no call line in the project at all:

- Code that runs when a module loads: registrations, logging setup, patches applied at import. Put it in the flow's first hop as a plain-word step.
- A library that calls back into project code because the project subclassed or overrode something: a trainer calling `compute_loss`, a base class calling `forward`. Write the hop with `-` under Called from, and say in "What happens" which library call invokes it.

A thread or task that the flow starts and then waits on or talks to stays in the same flow. Say which thread each hop runs on.

Every hop gets two locations: the line that makes the call and the line where the callee is defined. Read both. A location you did not open does not go in the map.

Every hop gets one evidence word:

- `read`: you opened the lines and the code alone tells you the target. That includes a registry or a lookup table you read in this repo, and an override whose base class you checked.
- `ran`: you watched it happen in step 4.
- `inferred`: the target depends on something you could not read: a value that arrives at run time, config that is not in the repo, a module swapped or patched while the program runs, reflection on a name built from data. You picked the likely target. Say in the hop what would settle it.
- `told`: the user told you. Only used on a later run.

Where a flow hands off (publishes a message, enqueues a job, spawns a process, schedules a callback), end it there and name the flow that picks it up: "continues in F7". If nothing in this repo picks it up, say that.

A handler that waits for something from outside is its own flow: a key press, a socket message, a timer, an interrupt. The flow that registers it ends with "continues in". A callback that runs straight away as part of the same work, such as a sort comparator or a promise chain, is a hop.

Early returns and thrown errors appear as hops only where they change the path. The Exits list under each flow is the complete set of ways out.

Where flows share a run of hops, trace it once and point the others at it with one row: "same as F2 from hop 4" for a shared tail, "same as F2 hops 4-9" for a shared middle. Do not copy the rows.

Collect what you could not work out. A flag read and never set, a handler registered under a name nobody sends, a call into a service whose code is elsewhere, an import of something no file defines. Each goes in the map once, with its `file:line`: under "Not resolved" in its flow, or under "Open questions" at the end when it spans flows or belongs to none.

Collect what goes wrong, separately. An issue is something the trace shows: on a path you can name, with a condition you can name, the flow ends somewhere the code did not mean it to. A delete that runs before the write that replaces it. An error caught and dropped. A value used before the check that guards it. A write that is not undone when the next step fails. An open question is what the code could not tell you. An issue is what it did tell you. If you cannot name the path and the condition, it is a question.

You are tracing, so record only what the trace crossed. Do not go looking for style problems, and do not review code that is on no flow.

### 4. Confirm one flow by running it

Reading can be wrong. Pick the flow the project exists for and watch it run, if that is safe.

Safe means the run cannot write to a datastore you do not own, call a paid or production service, send anything to a person, or flash a device. A test that covers the flow is the best choice. A dry-run flag, a local fixture or a `--help` path is next. If the main flow cannot be run safely, run a safe branch of it or a neighbouring flow, and say in the header exactly which path ran.

Use a tracer that records every function, not one that samples. `python3 -m trace --listfuncs` and `NODE_V8_COVERAGE=<scratchpad dir> node ...` both do. A sampling profiler misses short calls. Send any output to the scratchpad, never into the repo. Stop the run from leaving files behind too, for example with `PYTHONDONTWRITEBYTECODE=1`. Use the environment the repo already has. Do not create one or install anything.

Compare what ran with what you wrote. Change `read` to `ran` on a hop when the tracer lists it, or when the program's output could only have come from it. If the run disagrees with the trace, the run is right: fix the trace and look for the same mistake in the other flows.

If nothing can be run safely, or the repo does not run on this machine, skip this step and say so in the map and in the reply. Do not ask the user to set up an environment for it.

### 5. Write the map

Read `references/map-format.md` and follow it exactly. The checker in step 6 depends on the layout.

The order is fixed: header, inventory table, how the inventory was built, overview diagram, one section per flow, open questions, issues found while tracing. Every traced flow has its own section with its trigger, hop table, side effects, exits and diagram. Nothing about one flow lives in another flow's section except a pointer.

### 6. Check the map

```bash
python3 -I scripts/check_map.py <repo>/.agent-notes/flows/flows.md --root <repo>
```

The script path is relative to this skill's folder. It confirms that the fixed sections are present, that every location in the map exists, that every named call appears at the line given for it, that every traced entry point has a section with a hop table and a diagram, and that the evidence counts in the header match the rows. Its last line gives those counts, so copy them into the header. Fix what it reports and run it again until it prints `ok`. Do not hand over a map that fails, and do not make a failure go away by replacing a location with `-`.

The checker cannot tell whether a hop is missing, whether a plain-word step points at the right line, or whether a diagram renders. Re-read one flow against the code yourself before you reply.

When you run the humanizer's checker on the map, its list-of-three flag fires on factual lists inside table cells. Leave those.

### 7. Reply and stop

In this order:

1. The path to the map.
2. The inventory: one line per flow with its ID, trigger and starting location.
3. How much is proven: the count of hops by evidence word, and which flow you ran, or that you ran none and why.
4. The open questions, in full.
5. The issues found while tracing: one line each with its location, or that there were none.
6. One line asking what is missing or wrong.

Then stop. Do not suggest where a feature should go or what to refactor, and do not fix an issue. The issues section says what happens and when. What to do about it is the user's call.

## One function: `--entrypoint <path>:<line>`

The user points at a function and wants to know how it is reached, what goes into it, and what it does to what goes in. You answer from the code and from a run, with values you found. You never make up an input to have something to show.

Do the "Where files go" checks first. Then eight steps, in order.

### E1. Name the target

Open the file at the line. The target is the function that encloses that line, and its location is the line its definition starts on. Say the name and location back in one line. If the line is not inside a function, or the file is not there, say so and stop.

### E2. Find every call site

Search the tracked and untracked files for the name as a whole word, then read each hit. Keep the calls. Keep the references that pass the function along without calling it too: a handler registration, an export, a table of functions, a name built into a string. Each of those leads to a call you still have to find.

If nothing calls it, work out which is true and say it: it is an entry point itself, it is exported for code outside this repo, or it is dead.

### E3. Trace back to the entry point

From each call site, find the function that contains it, then that function's call sites, and keep going until you reach a real entry point as `references/entry-points.md` defines one. Read that file now if you have not this session. Write the path top down with the hop rules from step 3.

If `flows.md` exists, check it is from the current commit and reuse its flow IDs. Do not trust its line numbers without opening them.

If more than about five distinct paths lead to the function, list them and ask which to trace in full. The others stay in the call-site table.

### E4. Find the inputs and where they come from

The parameters are the start of the list. Add everything else the function reads, in its own body and in the project functions it calls: the receiver, module or global state, environment variables, files, datastores, the clock, randomness. A function with one parameter often has five inputs.

For each input, follow it backward along the path from E3 until you reach where the value is first produced: a request field, a key press, a line in a file, a row, a constant. Each step back is a `file:line` you opened. Note every place the value is transformed on the way.

### E5. Trace forward and watch the inputs

Trace the body with the rules from step 3, including what it says about open questions and issues. For each input, settle one question: after the function returns, is the thing the caller supplied different?

- It is changed in place when the function writes to the object, file or store it was given. Look for assignment to a property or index, mutating methods (`push`, `append`, `sort`, `update`, `delete`), and writes to the same path or table it read.
- It is copied and changed when the function makes its own copy first and works on that.
- It is left alone when it is only read.

When an input is changed in place, find who else holds it: the caller's variable, a cache, a closure, a module-level collection. A copy made at the call site, such as a spread or a `list(...)`, cuts that link, and that is worth saying too.

### E6. Build the worked example from real values

Read `references/function-format.md`.

Take each input's example value from somewhere you can point at, in this order: a test that calls the function, a fixture or data file the function reads, a literal at a call site, the value the entry point would produce for a concrete action ("one press of space on the first row"). Record the location next to the value.

If an input has no value you can find, do not invent one. Write "none found", put it in the open questions, and ask the user for a real one in the reply.

### E7. Reproduce it

Run it, if step 4's safety rule allows. Point every write at the scratchpad first: a home or data directory override, a temp database, the network stubbed out. If the function's writes cannot be redirected, do not run it.

Two runs do two different jobs, and the trace wants both:

- **A harness for the values.** A small script kept in the scratchpad that imports the function, deep-copies the inputs, calls it with the example values, and prints each input and each store before and after. This is where the Before and After columns come from.
- **A traced run from the real entry point.** Drive the entry point with the action that produces the example values, with the function tracer from step 4 on. This shows the function is reached the way the path says and how many times each callee ran. A function tracer does not show values.

Compare what the two runs leave behind: the files, the rows, the output. They must match. If they differ, the harness is feeding the function something the real path does not, and the inputs table is wrong.

A debugger breakpoint on the target during the real run gives values and path in one go. Use it when the runtime has a debugger you can script. Do not edit the project to add prints.

If you ran neither, the example is worked by hand. Say that in the header and in the reply. Mark the hops `read`.

### E8. Write, check, reply and stop

Write `.agent-notes/flows/<function>.md` in the layout from `references/function-format.md`. Run the checker on it as in step 6 and fix what it reports. It also confirms that every input has a provenance, a cited value and an outcome, and that the diagram points at the target.

Reply in this order:

1. The path to the file.
2. Where the function sits: the entry point, the chain of calls down to it, in one line.
3. Each input: where it comes from and what happens to it, one line each.
4. Whether the example was reproduced, and with what command.
5. The open questions, in full, and any input you need a real value for.
6. The issues found while tracing: one line each with its location, or that there were none.

Then stop, as in step 7.

## When the user comes back

- They correct a hop or answer an open question: update the map, mark those hops `told`, run the checker, and say what changed.
- They fix an issue, or ask you to: once the code has changed, trace the affected flow again from the new code. The line numbers have moved. Drop the issue from the file only when the new trace no longer shows it.
- They ask to trace flows that were left as `no`: go to step 3 for those and add their sections.
- They say what they want to change or add: this skill is finished. That is ordinary work, and the map is what you read first.

## Not this skill

- What the project is, its stack, or how to set it up and deploy it. That is `help-me-understand`.
- Fixing a failure. That is ordinary work. Read the map first if there is one.
- Deciding where a module boundary should sit. That is `improve-this-module`.
- A spec for the change. That is `spec-this-out`.
- Reviewing a diff. That is `/code-review`.
- Running on its own because a repo is unfamiliar. The user has to name this skill.
