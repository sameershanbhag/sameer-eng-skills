# Dependency kinds

A reshaped module still has to reach the same databases, services, clocks and files. The kind of dependency decides where the seam goes, what the production code plugs in, and what the tests plug in. Sort every dependency of the target into one of the four kinds below before writing the proposal, and put the table in the proposal.

```
dependency          kind   production plug-in     test plug-in
orders table        B      psycopg pool           pglite / sqlite / testcontainers
clock               B      datetime.now           FixedClock
pricing-service     C      HttpPricing            RecordingPricing (in memory)
stripe              D      StripeAdapter (tiny)   FakePayments
```

## Kind A: in memory

Pure computation and data structures. Parsing, arithmetic, validation, sorting, building a response from values already in hand.

Rule: no seam. Call it directly and test it directly. Adding a protocol or abstract base in front of a pure function so it can be mocked is the most common way to make code shallower while believing you are improving it.

```python
# no seam needed; test with literals
def tax_for(subtotal: Money, rate: Decimal) -> Money:
    return (subtotal * rate).quantize(Decimal("0.01"))
```

## Kind B: a local stand-in exists

Things you can run for real in the test process or on the developer's machine, fast enough to use in every test run.

| Dependency | Stand-ins that are close enough to trust |
|---|---|
| Postgres | pglite via a thin shim, `testcontainers-python`, or sqlite in memory when you avoid Postgres-only SQL |
| SQLite | `sqlite3.connect(":memory:")` |
| Redis | `fakeredis` |
| Filesystem | `tmp_path` fixture in pytest, or `pyfakefs` |
| Object storage | `moto` for S3, or a local directory behind the same small interface |
| Clock | a `Clock` protocol with `FixedClock` in tests |
| Randomness | pass a `random.Random(seed)` in |
| Message queue | an in-process list with the same `publish` method |

Rule: use the stand-in in tests, and keep the seam internal. The module's public interface does not mention the database. Its constructor takes a connection or a session factory, and tests hand it the stand-in. Callers cannot tell a seam exists.

```python
class Orders:
    def __init__(self, conn: Connection, clock: Clock):
        self._conn, self._clock = conn, clock

    def place(self, draft: Draft) -> Order:
        order = _validated(draft, now=self._clock.now())
        self._conn.execute(INSERT_ORDER, order.as_row())
        return order
```

```python
@pytest.fixture
def orders():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    return Orders(conn, FixedClock(datetime(2026, 1, 1)))

def test_place_assigns_created_at(orders):
    order = orders.place(Draft(lines=[...]))
    assert order.created_at == datetime(2026, 1, 1)
```

Tests like this exercise real SQL and real constraints, which is why Kind B is worth the setup. Do not mock the connection when you can use a stand-in; a mocked connection tests that you called `execute`, not that the query is right.

## Kind C: yours, but across a network

Your own other services, internal HTTP or gRPC APIs, queues you publish to, caches you share.

Rule: put a seam at the module edge, and describe it in the module's own words, not the transport's. Production plugs in an adapter that speaks HTTP or gRPC. Tests plug in an in-memory adapter that records calls and returns canned answers. All the decisions stay in the deep module; the adapter only moves bytes.

```python
class PricingPort(Protocol):
    def quote(self, lines: list[Line], region: str) -> Quote: ...

class HttpPricing:                       # production adapter
    def __init__(self, base_url: str, http: httpx.Client): ...
    def quote(self, lines, region):
        r = self._http.post(f"{self._base}/quote", json={...}, timeout=2)
        r.raise_for_status()
        return Quote.from_json(r.json())

class RecordingPricing:                  # test adapter
    def __init__(self, answer: Quote):
        self.answer, self.calls = answer, []
    def quote(self, lines, region):
        self.calls.append((lines, region))
        return self.answer
```

```python
class Checkout:
    def __init__(self, orders: Orders, pricing: PricingPort): ...
    def total(self, draft: Draft) -> Money:
        q = self._pricing.quote(draft.lines, draft.region)
        return q.subtotal + tax_for(q.subtotal, q.tax_rate)
```

What goes in the port: the two or three operations this module needs, with this module's types. What stays out: pagination details, auth headers, retry policy, URL shapes. If the port starts to look like the remote API's full surface, it is the wrong seam.

Phrase it in the proposal as: the module owns the decisions, the adapter owns the wire.

## Kind D: someone else's

Third-party services you do not control and cannot run locally: payment processors, email senders, identity providers, LLM APIs.

Rule: the same seam as Kind C, with one more constraint. The production adapter is the one piece you cannot test for real, so keep it small enough to review by eye, and push every decision inward. Retry policy, idempotency keys, mapping their error codes to yours, deciding what to do on a timeout: all of that lives behind the seam, where the fake adapter can exercise it.

```python
class Payments(Protocol):
    def charge(self, amount: Money, idem_key: str) -> ChargeResult: ...

class StripePayments:                         # as thin as possible
    def charge(self, amount, idem_key):
        try:
            c = self._client.charges.create(amount=amount.cents, currency="usd",
                                            idempotency_key=idem_key)
        except stripe.error.CardError as e:
            return ChargeResult.declined(e.code)
        except stripe.error.APIConnectionError as e:
            raise PaymentsUnavailable() from e
        return ChargeResult.ok(c.id)

class FakePayments:
    def __init__(self, outcomes: list[ChargeResult]): ...
    def charge(self, amount, idem_key):
        self.calls.append((amount, idem_key))
        return self._outcomes.pop(0)
```

The retry and the decline handling then live in the deep module and are tested with `FakePayments([declined, ok])`, no network involved.

## The two-things rule

A seam earns its place only when at least two different things will plug into it. Production plus a test double counts. Production alone does not. If you cannot name the second adapter, do not add the seam; call the thing directly and accept that its tests are integration tests.

Two corollaries:

- Do not expose a seam through the public interface because tests use it. Internal seams are for the module's own tests. A caller should not be able to see them.
- Do not add a port for a Kind B dependency "for consistency". A real sqlite is a better test than a fake repository, and cheaper to maintain.

## Tests after the change: replace, do not stack

- New tests go at the new interface and assert what a caller can observe. For `Checkout.total`, assert the number, not that `pricing.quote` was called with particular arguments, unless the call itself is the behaviour (an event must be published exactly once).
- Delete the old tests that covered pieces which no longer exist as separate modules. Keeping them means the next refactor has to update two layers of tests, and the old layer asserts on shapes that no longer matter.
- A good test survives an internal rewrite unchanged. If a test must change when the implementation changes but the behaviour did not, it was testing past the interface. Rewrite it or remove it.
- Count the fixtures. A test that needs six fixtures to call one function is reporting that the interface demands too much. That is diagnosis evidence; note it in the report.
