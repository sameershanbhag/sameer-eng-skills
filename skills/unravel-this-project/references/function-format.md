# The function trace file

`.agent-notes/flows/<function>.md`, written by `--entrypoint` mode. One function per file. It uses the same locations, the same hop table and the same diagram vocabulary as the map, so read `map-format.md` first. This file only covers what is different.

`scripts/check_map.py` picks this mode from the first heading. Keep the heading text and the column names exactly as shown.

## File name

The function's name: `installSkills.md`. A method is `Class.method.md`. If two functions in the repo share a name, add the file's stem: `save-orders_repo.md`.

## Layout

````markdown
# Function: <name>

Target: `<path>:<line of the definition>`. Read on <YYYY-MM-DD> at commit <short sha><, with uncommitted changes or untracked files, if any>.
Evidence: <n> hops read, <n> ran, <n> inferred, <n> told.
Example: <where the example values came from, in one sentence>. Reproduced: <the command that reproduced them, or "no, worked by hand, because ...">.

## Call sites

| # | Called from | Inside | Arguments as written |
|---|---|---|---|
| 1 | `src/orders/api.py:47` | `post_order()` | `create_order(cart, user.id)` |

<If there are none: say whether the function is itself an entry point, is exported for others, or is dead.>

## Inputs

| Input | Kind | Comes from | Example value | Value source |
|---|---|---|---|---|
| `cart` | parameter | `src/orders/api.py:44` | `{"items": [{"sku": "A1", "qty": 2}]}` | `tests/orders/test_api.py:31` |
| `TAX_RATE` | environment | `src/config.py:12` | `"0.2"` | `.env.example:7` |
| `orders` table | datastore | `src/orders/repo.py:40` | no rows | captured from the run below |

## Path to the function

Entry point: <the trigger, with its flow ID if `flows.md` exists>.

| # | Call | Called from | Defined at | What happens | Evidence |
|---|---|---|---|---|---|
| 1 | `post_order()` | `src/app.py:31` | `src/orders/api.py:42` | Parses the body into `cart`. | read |
| 2 | `create_order()` | `src/orders/api.py:47` | `src/orders/service.py:60` | Calls the target with `cart` and the user id. | ran |

## Inside the function

| # | Call | Called from | Defined at | What happens | Evidence |
|---|---|---|---|---|---|
| 1 | `price()` | `src/orders/service.py:63` | `src/orders/pricing.py:10` | Adds `total` to each item of `cart`. | ran |

Returns: <what it hands back, and where>.
Side effects: <as in the map, a table or "none.">

## What happens to each input

| Input | Outcome | Where | Who still holds it |
|---|---|---|---|
| `cart` | changed in place | `src/orders/pricing.py:14` | The caller at `src/orders/api.py:47` keeps the same object and returns it to the client at line 52. |
| `TAX_RATE` | left alone | - | - |
| `orders` table | changed in place | `src/orders/repo.py:25` | - |

## Worked example

Input values as in the table above.

| Step | Where | Value | Before | After |
|---|---|---|---|---|
| 1 | `src/orders/pricing.py:14` | `cart.items[0]` | `{"sku": "A1", "qty": 2}` | `{"sku": "A1", "qty": 2, "total": 4.8}` |
| 2 | `src/orders/repo.py:25` | `orders` table | no rows | 1 row, id 1, total 4.8 |
| 3 | `src/orders/service.py:88` | return value | - | `{"id": 1, "total": 4.8}` |

## Diagram

```mermaid
flowchart TD
  E(["POST /orders<br/>src/app.py:31"])
  A["1. post_order<br/>src/orders/api.py:42"]
  T["2. create_order<br/>src/orders/service.py:60"]
  HERE(["--entrypoint is here"])
  P["price<br/>src/orders/pricing.py:10"]
  D[("orders<br/>src/orders/repo.py:25")]
  E --> A --> T
  HERE ==> T
  T --> P
  T -- "SQL insert" --> D
```

## Open questions

1. <A concrete question with a location, or "None.">

## Issues found while tracing

### 1. <What goes wrong, in one line>

Where: `src/orders/pricing.py:14`, inside hop 1.
When: <the condition that sets it off>.
What happens: <the path, step by step, and what state is left behind>.
Seen: <read, or ran and how>.
````

## Rules

- **Target** is the line the definition starts on, whatever line the user pointed at. The function's name must be on that line.
- **Call sites** lists every one, including a reference that passes the function along without calling it. "Inside" is the enclosing function, or "module level".
- **Inputs** has a row for every parameter, and a row for everything else the function reads: the receiver (`this`, `self`), module or global state, environment variables, files, datastores, the clock, randomness. Kind is one word for which of those it is.
- **Comes from** is the nearest place the value is produced: the line that builds the argument, sets the variable, or opens the file. The backward trace from there to the entry point is the "Path to the function" table.
- **Example value** is a value found, never made up. **Value source** is the location it was found at: a test, a fixture, a data file, a literal at a call site. When the value only exists at run time, write "captured" and what captured it. If no real value can be found for an input, leave the cell as "none found", say so under Open questions, and ask the user for one.
- **Path to the function** runs from the entry point down to the call of the target, which is its last row. With several call sites, give one table per distinct path under the same heading, each introduced by its "Entry point:" line. Its hop numbers are the numbers on the diagram.
- **Inside the function** follows the rules of the map's hop table. Hop numbers start again at 1 and are not shown on the diagram.
- **Outcome** is one of three phrases, exactly:
  - `changed in place`: the object, file or store the caller supplied is different afterwards.
  - `copied and changed`: the function works on its own copy and the original is untouched.
  - `left alone`: read and nothing else.
- **Who still holds it** names every other holder of a changed object: the caller's variable, a cache, a closure, a module-level list. This is the aliasing a debugger needs to know about. Write `-` when nobody else can see the change.
- Every input has exactly one row under "What happens to each input", spelled the same as in Inputs.
- **Worked example** has one row per change to a value, in the order it happens, and ends with the return value. Before and After are real values. Shorten a long one with "..." and keep the part that changed. A step that was not reproduced by running says so in the Example line of the header, not row by row.

- **Issues found while tracing** is the last section and follows the rules in `map-format.md`. Where names the hop as "path hop 3" or "inside hop 6". An input changed in place while another holder still uses the old value is the issue this mode finds most often.

## The diagram

One picture: the path from the entry point, the function, and what the function calls and touches.

- The target is a rectangle like any other call.
- Add one stadium node with the text `--entrypoint is here` and join it to the target with a thick arrow: `HERE ==> T`. That arrow is the only thick one on the picture.
- Nodes above the target carry the hop numbers from "Path to the function". Nodes below it carry no numbers.
- With several call sites, draw each path coming into the same target node.
