# Worked example

One target, taken through all six steps, so the expected depth of each step is visible. The project is invented but the shapes are the ones you will meet. Read this once; afterwards the step headings in SKILL.md should be enough.

The user said: "orders/writer.py is a mess, can you improve it?"

## Step 1: pin down the target

Read `orders/writer.py` (210 lines, one class `OrderWriter`). Grep its import sites:

```
api/orders.py, api/drafts.py, jobs/import_orders.py, jobs/reprice.py, cli/orders.py, billing/invoice.py
```

Six callers, one test file. Baseline:

```
$ pytest tests/orders -q
.......................F..                                           [100%]
1 failed, 25 passed in 2.1s
```

One pre-existing failure, `test_save_sends_email_once`, noted and left alone. Python 3.12, pytest, dependencies wired by a module-level `OrderWriter.init(db)` call at app startup.

## Step 2: diagnose

What a caller has to know today:

```
- call OrderWriter.init(db) once per process before any save         orders/writer.py:14
- pass skip_validation=True for drafts; api/drafts.py and             orders/writer.py:40
  jobs/import_orders.py do, cli/orders.py does not and crashes on drafts
- pass notify=False from jobs or users get emailed on every reprice   orders/writer.py:40, jobs/reprice.py:22
- catch ValidationError and psycopg.Error separately                 api/orders.py:120-131
- have ORDERS_REGION in the environment                              orders/writer.py:52
- check order.region yourself first; save does not                   api/orders.py:61, jobs/reprice.py:30
```

Evidence:

- Caller burden: two boolean flags (anti-pattern 4), a hidden env read (1), a required `init` (6), library exceptions escaping (7).
- Scatter: the region check appears before 4 of 6 calls and is missing from `cli/orders.py:18` and `billing/invoice.py:77` (5).
- Co-change:
  ```
  41 commits touch orders/writer.py
    tests/orders/test_writer.py   29  70%
    api/orders.py                 18  43%
    orders/validation.py          16  39%
    jobs/import_orders.py         11  26%
  ```
  `validation.py` is 60 lines and only `writer.py` imports it. They are one module.
- Test reach: 9 of 26 tests patch `orders.writer.psycopg.connect`; 4 call `writer._validate_lines` directly (9).

The problem in one sentence: `save` pushes validation, region rules and notification policy out to its six callers through two flags and an unchecked precondition, so two callers are already wrong, and the tests pin the internals instead of the behaviour.

## Step 3: sort dependencies

```
dependency        kind   production            test
postgres          B      psycopg pool          sqlite :memory: (schema is portable)
email sender      C      SmtpMailer            RecordingMailer
clock             B      datetime.now          FixedClock
ORDERS_REGION     A      read once at startup  passed as a value
```

## Step 4: propose

**New interface**

```python
class Orders:
    def __init__(self, conn: Connection, mailer: Mailer, clock: Clock, regions: frozenset[str]): ...
    def place(self, draft: Draft) -> Order: ...      # validates, prices, saves, emails once
    def save_draft(self, draft: Draft) -> Order: ... # saves only; no validation, no email
    def reprice(self, order_id: str) -> Order: ...   # saves; no email

class UnsupportedRegion(OrdersError): ...
class InvalidOrder(OrdersError): ...
class OrdersUnavailable(OrdersError): ...            # wraps database failures
```

No call order. No flags. No environment. Three exceptions, all subclasses of one base, all in this module's terms.

**Usage, most common caller (`api/orders.py`)**

```python
# before
if order.region not in SUPPORTED_REGIONS:
    raise Unsupported(order.region)
try:
    OrderWriter.save(order, skip_validation=False, notify=True)
except ValidationError as e:
    return 400, str(e)
except psycopg.Error:
    return 503, "retry"

# after
try:
    orders.place(draft)
except InvalidOrder as e:          # includes UnsupportedRegion
    return 400, str(e)
except OrdersUnavailable:
    return 503, "retry"
```

**What moves inside**: the region check (from 4 callers), the email-once rule (currently a flag the callers get wrong), all of `validation.py`, the env read (now a constructor value read once at startup).

**Dependencies and seams**: the table above. One real seam, `Mailer`, with `SmtpMailer` and `RecordingMailer`. Database is Kind B, no port; tests use sqlite.

**What gets deleted**: `OrderWriter.init`, both flags, `orders/validation.py` as a separate file, the 9 tests that patch psycopg, the 4 tests that call `_validate_lines`, the region check at 4 call sites.

**Where it is thin**: `billing/invoice.py` calls `save` with `notify=False` on an already-placed order to update a field. Under the new interface that becomes `reprice`, which is a misleading name for what it does. If a fourth caller like this appears, the right move is an `update(order_id, **fields)` entry point, and that is a bigger interface than proposed.

What a caller has to know after:

```
- construct Orders once with conn, mailer, clock, regions (done at startup)
- call place / save_draft / reprice
- catch InvalidOrder or OrdersUnavailable
```

Six facts became three, and the three are visible in the signature.

Shown to the user. They asked that `reprice` be renamed `update_pricing`. Revised, shown again, yes.

## Step 5: make the change

1. Wrote `tests/orders/test_orders.py` with 14 tests against `Orders`, using sqlite and `RecordingMailer`. All fail with `ImportError`.
2. Created `orders/service.py` with `Orders`, moving the bodies of `OrderWriter.save` and `validation.py` into it. 14 pass. Old 26 still run against the old class: 25 pass, same 1 pre-existing failure.
3. Migrated callers one per commit-sized step: `api/orders.py` (suite green), `api/drafts.py` (green), `jobs/import_orders.py` (green), `jobs/reprice.py` (green), `cli/orders.py` (green; this caller gains the region check it was missing), `billing/invoice.py` (green).
4. Deleted `OrderWriter`, `validation.py`, and the 13 tests listed. Suite: 27 pass, 0 fail. The pre-existing failure was in a deleted test that patched psycopg to simulate a double send; the behaviour is now covered by `test_place_emails_once`, which passes.

## Step 6: report

Before and after lists as above.

Moved: `orders/writer.py` and `orders/validation.py` into `orders/service.py`; region check from 4 callers into `Orders._validated`; email policy from a flag into `place` only.

Deleted: `OrderWriter.init`, `skip_validation`, `notify`, `orders/validation.py`, 13 tests.

```
$ pytest tests/orders -q      # before
1 failed, 25 passed in 2.1s
$ pytest tests/orders -q      # after
27 passed in 1.4s
```

Things I saw and left alone:

- `api/orders.py:140-170` builds the HTTP response by hand in three branches; a small `respond(result)` would remove it.
- `jobs/reprice.py` loads every order into memory before looping; fine today, will not be at scale.
- `billing/invoice.py:77` uses `update_pricing` to change a shipping field. Candidate for a proper `update` entry point if a second such caller appears.
