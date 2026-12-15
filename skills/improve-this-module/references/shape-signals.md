# Shape signals

Evidence you can collect about a module before deciding anything. For each signal: what to look for, how to get it, what the output looks like, and what it usually means. None is a verdict alone. Two or three pointing the same way is a diagnosis.

Depth cannot be computed from line counts. A fat implementation behind a tidy interface is the goal, so rewarding fat would be backwards, and a one-line function can be deep if it hides a decision every caller used to make. Measure what the caller must know, and what the history shows.

## 1. Caller burden

Count, for each public entry point of the module:

| Count | How to get it | Threshold worth noting |
|---|---|---|
| Positional and keyword parameters | read the `def` | more than 4, or any `bool` that switches behaviour |
| Hidden inputs | grep the body for `os.environ`, `settings.`, `config.`, module globals, `datetime.now`, `random.` | any |
| Required call order | look for `init`, `setup`, `connect`, `load` methods and for "must be called before" in comments or docstrings | any |
| Exception types a caller must handle | grep `raise` in the body and everything it calls one level down, then `except` in the callers | callers catching more than 2 types, or catching library types |
| Shared state touched | module-level mutable names, class attributes assigned in methods, singletons | any a caller can observe between calls |

```bash
grep -nE "os\.environ|getenv|settings\.|config\.|datetime\.now|random\." orders/writer.py
grep -nE "^\s*raise " orders/writer.py
grep -rnE "except .*(ValidationError|psycopg)" --include='*.py' . | grep -v tests/
```

Write the result as a literal list titled "what a caller has to know today", with a file:line for each item. It becomes the before column of the final report. Example:

```
To use OrderWriter.save a caller must:
- call OrderWriter.init(db) once per process first              orders/writer.py:14
- pass skip_validation=True for drafts (2 of 6 callers know)    api/drafts.py:88, jobs/import_orders.py:41
- catch ValidationError and psycopg.Error                        api/orders.py:120-131
- have ORDERS_REGION set in the environment                      orders/writer.py:52
- not call save twice for the same order (sends two emails)      orders/writer.py:77
```

## 2. Pass-throughs

A function whose body is one call onward with the same arguments, possibly renamed or reordered.

```bash
# rough: single-line bodies that only return a call
grep -nB2 -E "^\s+return \w+(\.\w+)*\(.*\)\s*$" orders/service.py | grep -E "def |return"
```

Read each candidate and apply the deletion question: remove this function and point its callers at what it calls. If nothing gets harder, it is a pass-through and its interface is pure cost. If a block of logic would reappear at every call site, it earns its place.

Three or more pass-throughs in one class usually means the whole class is a layer with no job. See anti-pattern 3.

## 3. Scatter

The same decision made in more than one caller. Typical forms: the same validation before the call, the same default filled in, the same `if` on the same field, the same `try/except` wrapping, the same post-processing of the result.

```bash
# list callers with three lines of context before each call
grep -rn -B3 "pricing.quote(" --include='*.py' . | grep -v tests/
```

Read the context blocks side by side. Example of what scatter looks like in the output:

```
api/orders.py-61-    if order.region not in SUPPORTED_REGIONS:
api/orders.py-62-        raise Unsupported(order.region)
api/orders.py:63:    quote = pricing.quote(order)
--
jobs/reprice.py-30-    if order.region not in SUPPORTED_REGIONS:
jobs/reprice.py-31-        continue
jobs/reprice.py:32:    quote = pricing.quote(order)
--
cli/quote.py:18:    quote = pricing.quote(order)
```

Two callers check, one does not. That is the strongest signal there is: behaviour that belongs inside the module is living outside it, and the third caller is already a bug.

## 4. Co-change

Files that change together in commit after commit are one module split across files. Git already knows this.

```bash
python3 scripts/cochange.py orders/writer.py                    # last 200 commits
python3 scripts/cochange.py orders/writer.py --since 12m --min 3
```

Example output:

```
41 commits touch orders/writer.py
  tests/orders/test_writer.py        29   70%
  api/orders.py                      18   43%
  orders/validation.py               16   39%
  jobs/import_orders.py              11   26%
  billing/invoice.py                  7   17%
```

How to read it:

- Target plus its own test file: expected. Ignore.
- Target plus a caller, repeatedly (`api/orders.py` at 43%): the caller holds knowledge that belongs inside the target. Usually scatter (signal 3) or a flag parameter.
- Target plus a sibling in the same package (`orders/validation.py` at 39%): the seam between them is in the wrong place. Candidates for merging.
- Target plus something far away in the tree (`billing/invoice.py`): a hidden dependency. Look for a shared global, a duplicated constant, or an event both react to.

Put the table in the diagnosis. It is the one piece of evidence the user cannot argue with.

## 5. Test reach

Open the tests for the module and look at what they touch.

```bash
grep -nE "\._[a-z]|monkeypatch|patch\(|mock\." tests/orders/test_writer.py | head -30
```

- Tests calling private helpers (`writer._validate_lines`), reading private attributes, or patching things the module creates for itself (`patch("orders.writer.psycopg.connect")`) are testing past the interface. They break on any refactor, which is why nobody refactors. Anti-pattern 9.
- Tests with a long setup block before one call are reporting the caller burden from signal 1 in a second form. Count the fixtures.
- Tests that only exercise the pass-throughs from signal 2 are coverage without protection.
- No tests: see "When there are no tests" in SKILL.md.

## 6. Fan-in and fan-out

Rough but useful.

```bash
grep -rln "from orders.writer import\|import orders.writer" --include='*.py' . | grep -v tests/ | wc -l   # fan-in
grep -nE "^from |^import " orders/writer.py | wc -l                                                     # fan-out
```

- High fan-in with a large interface: every interface change ripples far. Deepen this first; it has the biggest payoff.
- Fan-in of one: ask whether it should be a separate module at all. Often it is a pass-through or a premature seam.
- High fan-out through a small interface: already deep. Leave it alone unless scatter says otherwise.

## Writing the diagnosis

One short paragraph per signal that fired, each with its evidence and a file:line. Name the anti-pattern where one applies. Then one sentence stating the problem in plain words, for example:

> Three callers each validate the region and fill in the default currency before calling `save`, one of them forgets the region check, and `writer.py` and `validation.py` have changed together in 16 of the last 41 commits.

That sentence is what the proposal has to fix. If no signal fires, say the module is in reasonable shape and ask what specifically bothers the user; often it is naming or file placement, which is a smaller job.
