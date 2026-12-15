# Distributed checklist

Answer every line in the architecture section when the target runs as more than one process, or calls anything over a network. One line each, with the file or config that backs the answer. "Not applicable" is allowed only with a reason.

## Topology

- How many instances of the code that handles this run at once? From replica counts, autoscaling config, worker pool sizes.
- Is there anything that must run on exactly one instance at a time? Leader election, a cron, a singleton consumer. How is that enforced today?
- Which instance handles a given request, and does it matter? Sticky sessions, partition keys, consistent hashing.

## State

- Where does state live between requests? Process memory, a shared store, a cache, a queue. Process memory is wrong for anything that has to survive a second instance or a restart. Say so if the design relies on it.
- Which reads need the latest write, and which can be stale? For each store, what consistency does it give, and is that enough?
- Is there a cache? What invalidates it, and what happens when invalidation is late?

## Requests crossing the network

- Which calls are idempotent, and how? Idempotency key, natural key, upsert. A retry on a non-idempotent call is a bug; name it.
- Timeouts, per call. Read from the client config. A missing timeout is a finding.
- Retries: how many, with what backoff, and what is not retried. Who retries, the caller or a queue?
- What does the caller get while a dependency is down? Error, cached value, degraded response, queued for later.
- Is there a circuit breaker or bulkhead in this repo already? Reuse it or say why not.

## Ordering and duplicates

- Can events or messages arrive out of order? What breaks if they do?
- Can the same event arrive twice? How does the consumer tell?
- Is there a sequence number, version or timestamp the consumer can use?

## Partial failure

- A write to store A succeeds and a write to store B fails. What is the state, and who fixes it? Saga, outbox, reconciliation job, or accepted inconsistency with a note.
- The process dies halfway through. What was committed, what was lost, and what happens on restart?
- A deploy puts old and new code side by side. Can the old code read what the new code wrote, and the reverse?

## Concurrency

- Two requests change the same entity at once. Optimistic lock, pessimistic lock, last write wins, or a conflict error. Which, and where is the version field?
- Any hot keys or hot rows the expected load will pile onto?

## Time

- Which clock is used, and is it trusted across instances? Anything that compares timestamps from two machines needs a note.
- Time zones and daylight saving, for anything scheduled or expiring.

## Observability

- For each line above that has a failure mode (a timeout, a duplicate, a partial write, a lost leader), which metric or alert in section 10 of the spec catches it? Point at it by name. A gap here is a gap in section 10.
