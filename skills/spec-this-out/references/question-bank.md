# Question bank

Questions for the interview, grouped by the spec section they fill. Ask only the ones the input left open, three or four at a time, with the group named. Offer a default where one is marked, so the user can say yes.

## Actors and trigger (fills sections 1 and 3)

- Who or what starts this? A person in a UI, another service, a scheduled job, an inbound webhook?
- What happens just before it, and what should be different just after?
- Who else is affected but does not trigger it? Support staff, finance, a downstream service?
- Is there an existing flow this replaces or sits next to? Where does it live in the repo?

## Outcome and goals (fills sections 1 and 2)

- When this is done, what can someone do that they cannot do today?
- How will you know it worked? A number, a dashboard, a complaint that stops?
- What would a reviewer wrongly assume is included? That is your non-goals list.
- Is there a deadline or an event this has to land before?

## Data in and out (fills sections 4, 7 and 8)

- What comes in? Fields, types, sizes, where they come from.
- What goes out, and to whom? A response, an event, a row, an email?
- Does any of this already exist as a table, model or endpoint? Which one?
- What must be remembered afterwards, and for how long?
- Does any of it count as personal or regulated data?

## Rules and edge cases (fills sections 4 and 9)

- What is allowed to be refused, and what does the caller see when it is?
- What happens if the same request arrives twice? Default: the second one is a no-op that returns the first result.
- What happens if two of these happen to the same thing at the same time?
- What is the biggest input you expect? The smallest? The empty one?
- Which existing behaviour must not change?

## Scale and environment (fills sections 3, 5 and 6)

- How many of these per second, per day? Now, and in a year? Default: ask for an order of magnitude, not a precise number.
- Does the service run as more than one instance? Read the repo first; ask only if the repo does not say.
- Which dependency is most likely to be slow or down, and what should happen then?
- Is there a latency budget? Default: match the slowest existing endpoint in the same service, and say which.
- Does this need to survive a deploy mid-flight?

## Security and compliance (fills section 5)

- Who may call this, and how is that checked today in this repo?
- Does anything need an audit trail? Who reads it?
- Any data that must not be logged?
- Any standard this has to meet: SOC 2, PCI, HIPAA, GDPR deletion?

## Observability and alerting (fills section 10)

- When this breaks at 3am, what is the first thing you'd want to see? That is your top dashboard panel.
- Which failures should page someone, and which can wait until morning?
- Who is on call for this service today, and what do they already have in front of them?
- Is there a metrics or alerting convention in the repo already? Read it first; ask only if there is none.
- Any failure you would rather find out about from a metric than from a customer? Default: all of them in section 9.

## Rollout (fills section 11)

- Can this ship dark behind a flag? Default: yes, named after the feature.
- Are there old clients or old messages that will still be around after deploy?
- What would make you roll it back, and how fast do you need to?
- Who needs to know when it ships?

## Acceptance (fills sections 4 and 12)

- For each FR so far: "Given X, when Y, then Z." Can you confirm or correct each one?
- Which of my open questions can you answer now, and which need someone else?
- Is there anything in the source document you no longer agree with?

## Closing the interview

Stop when every mandatory section can be filled or honestly marked open. Before writing, read the FR list back to the user in one message and ask them to confirm or strike each one. That read-back catches more than any single question.
