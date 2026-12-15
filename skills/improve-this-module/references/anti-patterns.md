# Anti-patterns

Nine shapes that make a module shallow, in Python. For each: what it looks like, who pays and how, and the move that fixes it. Use the names in your diagnosis so the user can see the pattern and not just the symptom.

"Who pays" has three columns because the same shape hurts different people differently:

- **Caller**: what they must know or do that they should not have to.
- **Test**: what setup or trickery a test needs.
- **Maintainer**: where a change or a bug spreads to.

## 1. Hidden input

The module reads something the signature does not mention: an environment variable, a module-level global, a config singleton, the current time, a file on disk.

```python
import os
from datetime import datetime

def is_trial_expired(user):
    trial_days = int(os.environ.get("TRIAL_DAYS", "14"))
    return (datetime.now() - user.created_at).days > trial_days
```

Who pays. Caller: must know that `TRIAL_DAYS` exists and set it before calling, and must know the function depends on wall-clock time. Test: has to monkeypatch `os.environ` and `datetime.now`, and both patches are global, so tests cannot run in parallel and a forgotten teardown poisons the next test. Maintainer: when the trial length moves to the database, every caller that set the env var is now wrong in a way nothing detects.

Fix: inputs come in through the signature.

```python
def is_trial_expired(user, *, trial_days: int, now: datetime) -> bool:
    return (now - user.created_at).days > trial_days
```

The caller that owns configuration (usually one place near the entry point) reads the env var once and passes it in. Everyone else sees a pure function.

## 2. Hidden output

The module changes something the caller cannot see from the call: mutates its argument, writes a global, sends an event, writes a file, logs at a level that matters.

```python
def finalise(order):
    order.total = sum(l.price for l in order.lines)
    order.status = "final"
    EVENTS.publish("order.finalised", order.id)
```

Who pays. Caller: must know that `order` is different afterwards and that an event went out, so calling it twice is a bug and calling it in a dry run is a bug. Test: must inspect the argument after the call and must stub `EVENTS` or receive real events. Maintainer: the event publish is invisible at every call site, so when someone adds a retry loop around `finalise`, duplicate events ship.

Fix: return the new state, and make the side effect a separate, visible step.

```python
def finalised(order: Order) -> Order:
    return replace(order, total=sum(l.price for l in order.lines), status="final")

# at the one caller that should publish:
order = finalised(order)
events.publish("order.finalised", order.id)
```

If publishing really belongs with finalising, keep them together but take the event sink as a parameter so it shows in the signature.

## 3. Pass-through

A function whose whole job is to call another function with the same arguments.

```python
class OrderService:
    def __init__(self, repo):
        self._repo = repo

    def get(self, order_id):
        return self._repo.get(order_id)

    def save(self, order):
        return self._repo.save(order)

    def delete(self, order_id):
        return self._repo.delete(order_id)
```

Who pays. Caller: learns two interfaces to use one. Test: now mocks `OrderService` in some places and `OrderRepo` in others, and the two drift. Maintainer: every new repo method needs a matching service method, and the layer invites "just one small check" that nobody can find later.

Apply the deletion question. If callers can use `repo` directly and nothing is lost, delete the service. If the service exists because it will soon own real behaviour (validation, authorisation, events), then put that behaviour in now or wait until it exists. A layer that might one day do something is a layer that today does nothing.

## 4. Flag parameter

A boolean or mode parameter that switches the function between two behaviours.

```python
def save_order(order, skip_validation=False, dry_run=False, notify=True):
    if not skip_validation:
        validate(order)
    if dry_run:
        return order
    db.save(order)
    if notify:
        send_confirmation(order)
    return order
```

Who pays. Caller: must know which combinations are legal (is `dry_run=True, notify=True` meaningful?) and which callers use which, because the flags encode different callers' needs. Test: eight combinations of three flags, most of them untested. Maintainer: each new caller adds a flag, because that is cheaper than understanding the existing ones.

Fix: one entry point per real job, sharing private helpers.

```python
def save_order(order: Order) -> Order:
    validate(order)
    db.save(order)
    send_confirmation(order)
    return order

def save_draft(order: Order) -> Order:
    db.save(order)          # drafts skip validation and notification by design
    return order
```

If there really are two callers with different needs, there are two functions. If there is one caller passing every flag the same way, there is one function and no flags.

## 5. Scattered decision

The same rule applied by each caller before (or after) using the module, instead of inside it.

```python
# api/orders.py
if order.region not in SUPPORTED_REGIONS:
    raise Unsupported(order.region)
pricing.quote(order)

# jobs/reprice.py
if order.region not in SUPPORTED_REGIONS:
    log.warning("skip"); continue
pricing.quote(order)

# cli/quote.py
pricing.quote(order)   # forgot the check
```

Who pays. Caller: has to know the rule exists. The third caller did not. Test: the rule is tested in zero places or three. Maintainer: when a region is added, grep and hope.

Fix: the module owns its own preconditions.

```python
class Pricing:
    def quote(self, order: Order) -> Quote:
        if order.region not in self._regions:
            raise Unsupported(order.region)
        ...
```

Callers that want to skip silently catch `Unsupported`. The rule lives in one place, and the one place is the module that the rule is about.

## 6. Setup protocol

The module only works if calls happen in a particular order, and nothing enforces it.

```python
report = Report()
report.set_source(db)
report.set_range(start, end)
report.load()          # KeyError if you forgot set_range
report.render()        # empty if you forgot load
```

Who pays. Caller: must memorise the sequence; the error for getting it wrong is unrelated to the mistake. Test: every test repeats the four-step ritual. Maintainer: cannot add a step without visiting every caller.

Fix: make the only valid order the only possible order. Required inputs go in the constructor or in one function; intermediate states do not exist.

```python
def render_report(source: Source, start: date, end: date) -> str:
    rows = source.rows_between(start, end)
    return _render(rows)
```

If building really is expensive and multi-step, return a new object at each step so the type carries the state (`Report.for_range(...)` returns a `LoadedReport` that has `render`).

## 7. Leaky error surface

The module lets the errors of whatever it uses inside escape unchanged, so callers must know about its internals to handle failure.

```python
def fetch_profile(user_id):
    resp = requests.get(f"{BASE}/users/{user_id}", timeout=5)
    resp.raise_for_status()
    return Profile(**resp.json())
```

Who pays. Caller: must catch `requests.HTTPError`, `requests.Timeout`, `requests.ConnectionError`, `json.JSONDecodeError`, and `TypeError` from the constructor, and must know a 404 is an HTTPError with a particular status. Test: must construct those library exceptions to test handling. Maintainer: swapping `requests` for `httpx` breaks every caller's `except` clause.

Fix: the interface names its own failures, in its own terms, and translates at the edge.

```python
class ProfileNotFound(Exception): ...
class ProfileUnavailable(Exception): ...

def fetch_profile(user_id: str) -> Profile:
    try:
        resp = http.get(f"/users/{user_id}", timeout=5)
    except (Timeout, ConnectionError) as e:
        raise ProfileUnavailable(user_id) from e
    if resp.status_code == 404:
        raise ProfileNotFound(user_id)
    resp.raise_for_status()
    return Profile(**resp.json())
```

Two exceptions a caller can reason about, instead of five it has to go and look up.

## 8. God parameter

One huge object passed in because the module needs three fields of it.

```python
def shipping_cost(order, customer, settings, request):
    weight = sum(l.weight for l in order.lines)
    zone = settings.zones[customer.address.country]
    express = request.query.get("express") == "1"
    ...
```

Who pays. Caller: must construct a full `request`, `settings` and `customer` to get a shipping number, even in a CLI. Test: builds four fixtures to test arithmetic. Maintainer: cannot tell from the signature which fields matter, so cannot safely change `customer` or `settings`.

Fix: ask for what you use.

```python
def shipping_cost(weight_kg: Decimal, zone: Zone, express: bool) -> Money:
    ...
```

The caller that has the request does the three field lookups. The arithmetic becomes callable from anywhere and testable with literals.

## 9. Test-shaped interface

Public methods or parameters that exist only so tests can get in.

```python
class RateLimiter:
    def __init__(self, redis, _clock=None, _bucket_override=None):
        ...
    def _reset_for_tests(self): ...
    def _peek_bucket(self, key): ...
```

Who pays. Caller: sees methods they must not call and parameters they must not pass, and sometimes calls them anyway. Test: is coupled to the internals it was given access to, so it breaks on every refactor. Maintainer: cannot change the bucket representation without rewriting the tests.

Fix: test through the real interface with real dependencies swapped at a real seam. The clock is a legitimate dependency, so it becomes an ordinary public constructor parameter. Bucket state is observable through `allow()` returning False, so `_peek_bucket` goes. `_reset_for_tests` becomes "construct a new limiter with a fresh fake redis".

```python
class RateLimiter:
    def __init__(self, store: CounterStore, clock: Clock, limit: int, per: timedelta): ...
    def allow(self, key: str) -> bool: ...
```

```python
def test_blocks_after_limit():
    clock = FakeClock(start=0)
    rl = RateLimiter(InMemoryCounters(), clock, limit=2, per=timedelta(seconds=60))
    assert rl.allow("k") and rl.allow("k")
    assert not rl.allow("k")
    clock.advance(seconds=61)
    assert rl.allow("k")
```

## Reading a module against this list

Go through the nine in order and write down which ones apply, with a line number each. Most shallow modules show three or four at once, and they reinforce each other: a hidden input (1) is usually what forces the flag parameter (4), and the flag parameter is what makes callers scatter decisions (5). Fixing the root one often removes the others for free, so in the proposal, lead with the one the others depend on.
