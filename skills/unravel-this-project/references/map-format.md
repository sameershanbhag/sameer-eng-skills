# The map file

`.agent-notes/flows/flows.md`. Markdown, with Mermaid blocks for the diagrams. A person reads the diagrams. An agent reads the tables. Both must say the same thing, and the tables win when they disagree.

`scripts/check_map.py` parses this layout. Keep the heading text, the column names and the location syntax exactly as shown.

## Locations

A location is a path from the repo root, a colon and a line number, in backticks: `` `src/orders/api.py:42` ``. A range is `` `src/orders/api.py:42-58` ``. Nothing else goes in the backticks with it.

Inside a Mermaid label there are no backticks. Put the location on its own line of the label, after `<br/>`.

The line is the one a reader should land on: the line with the call, or the line that starts the definition.

Do not put anything else shaped like `name.ext:number` in backticks. Write a host and port such as example.com:443 as plain text, or the checker will look for a file.

## Layout

````markdown
# Flows: <project name>

Read from the code on <YYYY-MM-DD> at commit <short sha><, with uncommitted changes or untracked files, if any>.
Evidence: <n> hops read, <n> ran, <n> inferred, <n> told. Ran: <flow ID and the command, or "nothing, because ...">.

## Entry points

| ID | Trigger | Kind | Starts at | Traced |
|---|---|---|---|---|
| F1 | `POST /orders` | HTTP route | `src/orders/api.py:42` | yes |
| F2 | `orders.created` message | queue consumer | `src/billing/worker.py:17` | yes |
| F3 | `python -m tools.backfill` | CLI | `tools/backfill.py:88` | no |

Not traced, and why: <one line per `no`, or delete this line>.
Left out: <examples, prototypes, tooling, in one line, or delete this line>.

## How this inventory was built

| Kind | Command | Count |
|---|---|---|
| HTTP route | `grep -rn "@router\." src/` | 14 |

<One line for any count that does not match the table above, saying why.>

## Overview

```mermaid
flowchart LR
  ...
```

## F1. <short name of the flow>

Trigger: <who or what starts it, and how often if it is scheduled>.
Input: <what it receives>.
Ends with: <what is true afterwards, or what it returns>.

| # | Call | Called from | Defined at | What happens | Evidence |
|---|---|---|---|---|---|
| 1 | `require_user()` | `src/app.py:31` | `src/auth/guard.py:12` | Rejects with 401 when the session cookie is missing. | read |
| 2 | `create_order()` | `src/orders/api.py:47` | `src/orders/service.py:60` | Validates the cart and builds the order row. | ran |
| 3 | `repo.save()` | `src/orders/service.py:81` | `src/orders/repo.py:22` | Inserts into `orders`. | ran |
| 4 | `bus.publish()` | `src/orders/service.py:85` | - | Publishes `orders.created`. Continues in F2. | read |

Side effects:

| What | Where | When |
|---|---|---|
| Insert into `orders` | `src/orders/repo.py:25` | Always, after validation. |
| Publish `orders.created` | `src/orders/service.py:85` | Only when the insert commits. |

Exits:

- Returns 201 with the order id at `src/orders/api.py:52`.
- Raises `CartEmpty` at `src/orders/service.py:66`, turned into a 422 at `src/app.py:70`.

```mermaid
flowchart TD
  ...
```

Not resolved: <questions about this flow, each with a location, or "nothing">.

## Open questions

1. <A concrete question with a location, or "None.">

## Issues found while tracing

### 1. <What goes wrong, in one line>

Where: `src/billing/repo.py:12`, F2 hop 4.
When: <the condition that sets it off>.
What happens: <the path, step by step, and what state is left behind>.
Seen: <read, or ran and how>.
````

## Rules for the tables

- IDs are `F1`, `F2` and so on, in inventory order. A flow keeps its ID when the map is rewritten.
- Every row marked `yes` has a section headed `## F<n>. <name>`. A row marked `no` has none.
- The header's evidence line counts hop rows across all flows. Copy the numbers from the checker's last line.
- The hop table uses those six columns, in that order. A `|` is only allowed inside backticks, as in a shell pipeline. Anywhere else it splits the cell.
- **Call** is the callee in backticks, written as it appears in the code. A function ends in `()`. An external command in a shell script is written as the command, such as `git fetch`. A step that is not a call (a branch, a loop, a config read) is written in plain words, and the first thing in backticks in that cell, if any, must be a name that appears on the line.
- When a call lands in a definition with a different name, give both, joined by "as": `` `processor()` as `__call__` ``, `` `self.model()` as `forward` ``, `` `VoiceMapper()` as `__init__` ``. The first name is checked at Called from and the second at Defined at. Do not drop the backticks to get past the checker.
- **Called from** is `-` only when a library calls into project code and no project line makes the call.
- **Called from** is the line that makes the call, or the line of the step. **Defined at** is the first line of the callee's definition, and is never the same line as Called from. Use `-` when the callee is outside the repo (a library, the standard library, an external command, a remote service) and for a step that is not a call. Never use `-` for a function defined in this repo.
- The callee's name must appear as a whole word within two lines of each location you give. The checker tests this.
- **Evidence** is one word: `read`, `ran`, `inferred` or `told`. An `inferred` row says, in "What happens", what would settle it.
- A run of hops shared with another flow is one row: Call is plain text "same as F2 from hop 4" or "same as F2 hops 4-9", both locations `-`, evidence `read`.
- "Not resolved" holds the questions about that one flow. "Open questions" at the end holds the ones that span flows or belong to none. A question appears once.
- A flow with no side effects writes "Side effects: none." and no table.

## Rules for the issues section

It is the last section of the file, and it is always there. With nothing to report it holds one line: "None. Only the code on the traced flows was looked at."

- One `###` heading per issue, numbered, saying what goes wrong and not what to change: "A failed copy leaves the skill deleted", not "Use an atomic rename".
- **Where** is the location of the line that does the damage, then the flow and hop it belongs to.
- **When** is the condition, stated so someone could set it up: "the insert at line 12 fails after the charge at line 21 succeeded".
- **What happens** walks the path in order with locations, and ends with the state the system is left in. Two to five sentences.
- **Seen** is `read` when you worked it out from the code, or `ran` with the command when you made it happen in the scratchpad. Never make it happen against real data.
- No fix, no severity score, no advice. If the same point is already an open question, delete the question and keep the issue.

## Rules for the diagrams

Mermaid `flowchart`. `TD` for a flow, `LR` for the overview. Quote every label.

| Node | Mermaid | Means |
|---|---|---|
| Stadium | `E(["..."])` | The entry point, and each exit |
| Rectangle | `A["..."]` | A call into project code |
| Diamond | `C{"..."}` | A branch that changes where the flow goes |
| Cylinder | `D[("...")]` | A datastore or a file that gets read or written |
| Hexagon | `X{{"..."}}` | Something outside the repo that does work: a remote service, an external command, a device, another team's code |
| Parallelogram | `Q[/"..."/]` | A queue or topic |

| Edge | Mermaid | Means |
|---|---|---|
| Solid | `A --> B` | A direct call, in order |
| Labelled | `A -- "SQL insert" --> D` | Name the protocol or the operation whenever the target is not project code |
| Dashed | `A -. "inferred" .-> B` | Not a direct call: a hop marked `inferred`, a hand-off to another flow ("continues in F7"), or a registration ("registers F5"). The label says which. |

Each node label is the hop number and the name, then `<br/>`, then the location: `"3. repo.save<br/>src/orders/repo.py:22"`. The number is how a reader gets from a node to its row. For a call the location is the Defined at line, or the Called from line when Defined at is `-`. For a branch it is the line of the branch. Stores, outside services and exits have no hop number.

A read is an edge into the flow from a cylinder, labelled "read". A write is an edge out to it, labelled with the operation. An environment variable or config value that steers the flow is a diamond.

Draw one node per hop row while the flow has twelve rows or fewer. A longer flow gets a spine: collapse each run of hops that does one job into a single node, labelled with the range it covers, such as `"5-9. validate the cart<br/>src/orders/service.py:60"`. A collapsed node carries the location of its first hop. Keep every branch, store and outside service on the picture. Those are what a person debugging looks for.

A hexagon can sit in the middle of a flow when a library takes over and calls back into project code. A queue between two threads of one process is a parallelogram like any other queue.

The overview shows each entry point once, the modules they pass through and the stores and services they touch. It has no hop detail and its nodes carry no locations. Its job is to show which flows share code, because a change to shared code can break all of them.

Mermaid breaks on unquoted brackets, quotes inside labels and the word `end` as a node id. Keep node ids to letters and digits. Write `#quot;` if a label needs a quote mark.

## A complete small section

````markdown
## F2. Bill a new order

Trigger: an `orders.created` message, published by F1.
Input: the order id.
Ends with: an invoice row and a charge at the payment provider, or the message back on the queue.

| # | Call | Called from | Defined at | What happens | Evidence |
|---|---|---|---|---|---|
| 1 | `handle_created()` | `src/billing/worker.py:17` | `src/billing/worker.py:24` | Looks up the handler by message type in a dict, so the target is chosen at run time. A log line from one message would settle it. | inferred |
| 2 | `load_order()` | `src/billing/worker.py:27` | `src/orders/repo.py:40` | Reads the order. Returns early when it is already billed. | read |
| 3 | `charge()` | `src/billing/worker.py:33` | `src/billing/provider.py:15` | Calls the payment provider with an idempotency key built from the order id. | read |
| 4 | `invoices.insert()` | `src/billing/worker.py:36` | `src/billing/repo.py:9` | Writes the invoice. | read |

Side effects:

| What | Where | When |
|---|---|---|
| Charge at the provider | `src/billing/provider.py:21` | When the order is not yet billed. |
| Insert into `invoices` | `src/billing/repo.py:12` | After the charge succeeds. |

Exits:

- Acks the message at `src/billing/worker.py:38`.
- On `ProviderTimeout` at `src/billing/provider.py:27` the message is not acked and the queue redelivers it.

```mermaid
flowchart TD
  E(["orders.created message<br/>src/billing/worker.py:17"])
  A["1. handle_created<br/>src/billing/worker.py:24"]
  B["2. load_order<br/>src/orders/repo.py:40"]
  C{"already billed?<br/>src/billing/worker.py:29"}
  P["3. charge<br/>src/billing/provider.py:15"]
  X{{"payment provider<br/>src/billing/provider.py:21"}}
  I["4. invoices.insert<br/>src/billing/repo.py:9"]
  D[("invoices<br/>src/billing/repo.py:12")]
  K(["ack<br/>src/billing/worker.py:38"])
  E -. "inferred" .-> A
  A --> B --> C
  C -- "yes" --> K
  C -- "no" --> P
  P -- "HTTPS, idempotency key" --> X
  P --> I
  I -- "SQL insert" --> D
  I --> K
```

Not resolved: nothing retries a charge that succeeded when the insert at `src/billing/repo.py:12` then fails. Is that handled somewhere outside this repo?
````
