# Spec template

The spec has a header block and thirteen sections, in this order, always. Keep every section. A section that does not apply stays, with one line saying why it does not. The template is below, followed by notes on what each section must contain.

## The template

```markdown
# <Feature name>

| | |
|---|---|
| Status | Draft / Final |
| Repo | <path or URL> |
| Source | <what the requirements came from: link, file name, or "interview on <date>"> |
| Author | <user's name> with Claude |
| Last revised | <date> |

Revision log:
- <date>: first draft
- <date>: <what changed, one line>

## 1. Summary and goals
## 2. Non-goals
## 3. Actors and context
## 4. Functional requirements
## 5. Non-functional requirements
## 6. Architecture
## 7. Data model and state
## 8. API contracts
## 9. Failure modes and edge cases
## 10. Observability and alerting
## 11. Rollout, migration and compatibility
## 12. Open questions
## 13. Out of scope for the ticket
```

## What goes in each section

### 1. Summary and goals

Three to six sentences. What the feature does, who it is for, and why now. Then a short list of goals, each one something you could check later. "Refunds complete without a support ticket" is a goal. "Improve the refund experience" is not.

### 2. Non-goals

What this spec deliberately does not do, so nobody builds it by accident and nobody asks for it in review. Each line is a thing someone could reasonably expect and will not get.

### 3. Actors and context

- The actors: people, services, jobs, external systems. One line each, with what they do.
- Where this runs: the service or module it lands in, with paths. The environment: how many instances, what region, what platform. Read from the repo in step 3.
- What it talks to: every datastore, queue, cache and external API this touches, with the client library and version from the manifest.
- The existing code it changes or calls, as a list of paths.

### 4. Functional requirements

One per behaviour. Format:

```markdown
### FR-1: <short name>
<One sentence: when <trigger>, the system <does what> for <actor>.>

Acceptance:
- Given <state>, when <action>, then <observable result>.
- Given <state>, when <action>, then <observable result>.
```

Rules:
- Numbers never change once assigned. A dropped requirement is struck through, not renumbered.
- Acceptance criteria are checkable without talking to anyone. If one needs a judgement call, it is not finished.
- Error paths are their own FRs when they have their own behaviour. "FR-4: a refund on an already-refunded order returns 409" is a requirement, not an afterthought.
- Keep the user's domain words.

### 5. Non-functional requirements

Same format with `NFR-n`. Cover, with a number or a named standard for each:

- Latency and throughput at the entry point
- Scale: expected and peak volume, data growth
- Availability and what happens during a dependency outage
- Consistency: what must be exactly-once, what may be eventual
- Security: authn, authz, data classification, PII, audit
- Observability: the budget only (sampling rate, log volume, retention). The signals themselves go in section 10.
- Cost ceiling, if the user has one

A number the user did not give is written as "proposed: <value>, unconfirmed" and copied into section 12.

### 6. Architecture

- A diagram in a fenced block: the entry points, the modules touched, the stores, the queues, the external calls. ASCII or Mermaid, matching what the repo's docs already use.
- Prose walking one real request from entry to store and back, naming the files.
- The distributed checklist from `distributed-checklist.md`, answered line by line, when the target runs as more than one process or crosses a network. If it does not, one line saying so.
- Alternatives considered, one or two lines each, and why they lost.

### 7. Data model and state

- New or changed tables, collections, documents, with every field, type, nullability and index. Follow the repo's migration convention and name the file it came from.
- State machines, if any entity has states. Draw the transitions and say which actor causes each one.
- Retention and deletion.
- What is cached, where, and how it is invalidated.

### 8. API contracts

One block per endpoint, event or message. For HTTP:

```markdown
### POST /v1/orders/{id}/refunds

Auth: <scheme, from <file>>
Idempotency: <header or key, and how long it is honoured>
Version: <how this project versions, from <file>>

Request:
    { ... }           with each field's type, required or not, and limits

Responses:
    201  { ... }
    400  <when, and the error body shape this project uses, from <file>>
    404  <when>
    409  <when>
```

For events and messages: topic or queue name, producer, consumers, schema, ordering guarantee, delivery guarantee, and what a consumer does on a duplicate.

For internal function interfaces, when the change is a library rather than a service: the signatures, the errors, the call order.

### 9. Failure modes and edge cases

A table: what fails, how it is detected, what the user sees, what the system does, how it recovers. Include dependency outages, timeouts, partial writes, duplicate requests, out-of-order events, bad input, concurrent updates to the same entity, and the limits from section 5 being exceeded.

### 10. Observability and alerting

How a person finds out this is broken, and how they work out why. Every row in section 9 must map to something here.

- **Metrics**, by name, with type, labels and where in the code each is emitted. At minimum: request count and error count per outcome at the entry point, latency histogram, and one counter per failure mode in section 9 that matters. Follow the metric naming already used in the repo and say which file you copied it from.
- **Logs**: the events that get a log line, the level, and the fields on it (request id, entity id, outcome). What must never appear in a log, from section 5.
- **Traces**: the span names, and how the trace id travels across the queue or the outbound call.
- **Alerts**, as a table: condition, threshold, window, severity, who is paged, and the first thing they should check. Each alert names the failure mode in section 9 it catches. A failure mode with no alert and no reason is a finding.
- **Dashboard**: the panels a person opens during an incident, in order, each tied to a metric above.
- **Runbook**: for each alert, the steps to confirm it, the steps to mitigate, and how to tell it is over. Short, numbered, one block per alert.
- **Health and readiness**: what the health check covers and what it deliberately does not.

If the repo already has a metrics or alerting convention (a Prometheus rules file, a Datadog monitor definition, an OpenTelemetry setup), the alerts here are written in that format so they can be copied in.

### 11. Rollout, migration and compatibility

- Feature flag or not, and its name.
- Migration order: schema first, then code, then backfill, or whatever this needs. What runs during the window when old and new code coexist.
- Backward compatibility: old clients, old messages in a queue, old rows.
- How to roll back, and what cannot be rolled back.
- What to watch after deploy, naming the dashboard panels and alerts from section 10.

### 12. Open questions

Numbered. Each one: the question, why it matters, who can answer it, and the proposed answer if there is one. This list is what the user reads first on every revision. Empty is allowed and must be stated: "None. Everything above was confirmed."

### 13. Out of scope for the ticket

What a ticket written from this spec should not include, and what later tickets would cover. This is where the "phase 2" items go, each as one line.
