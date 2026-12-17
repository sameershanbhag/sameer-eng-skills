# Worked examples

Two prompts, before and after. Read them for the reasoning, not to copy the wording. The paths and commands are invented for the example. In a real run they come from the repo in front of you.

## 1. A code task

Before:

```
The orders export is slow. Make it faster.
```

The five questions:

- The practitioner measures first and finds the one thing that bounds the time. They do not start by reading code for things that look slow.
- The source is a timing of the real export on a production-sized dataset, and a profile of that run. A guess from reading the loop is not a source.
- The method is a baseline over several runs, then a CPU profile, then one change at a time with a rerun after each.
- The words: *bottleneck* (the single step that sets the total time), *N+1 query* (one query per row where one query for all rows would do), *p50* (the middle run, which one slow outlier cannot move).
- The proof is the same timing script run before and after, with the output files compared byte for byte.

Open choices: streaming rows versus building the file in memory is something a trial settles. Whether the export may drop the rarely used `notes` column is the user's call.

After:

```
Goal: the orders export finishes noticeably faster on a production-sized
dataset, with identical output.

Start from: scripts/export_orders.py and a run against the 60k-row fixture
in fixtures/orders_large.sql. Do not reason from the code alone.

How: time the export five times and record the p50. Take a CPU profile of
one run and name the bottleneck with file and line. Check the query log for
an N+1 query on line items. Change one thing, rerun, keep it only if the
p50 moves by more than the spread between runs.

Try before choosing: streaming rows to the file versus building it in
memory. Run both on the fixture and recommend one from the timings.

Ask me first: whether any column can be dropped from the export.

Done when: you show p50 before and after from the same script, the
bottleneck you removed, and a diff proving the two output files match.
```

What did not get added: caching, a progress bar, a new export format. Those are bigger. The user asked for faster.

## 2. A task with no code

Before:

```
Summarise why customers are cancelling.
```

The five questions:

- The practitioner separates what customers said from what they did, and counts before quoting.
- The source is the cancellation survey free text and the account events for the thirty days before each cancellation. Last quarter's slide about churn is someone else's summary.
- The method is to code each response into a reason, count the reasons, then check the top ones against behaviour.
- The words: *churn cohort* (customers grouped by the month they signed up, so old and new accounts are not mixed), *open coding* (reading responses and naming categories as they appear, with no list fixed in advance), *stated versus revealed reason* (what they wrote, against what their usage shows).
- The proof is a table anyone can recount: each reason, its count, and three verbatim responses.

Open choices: none an experiment settles. Which customer segment matters most to the business is the user's call.

After:

```
Goal: a ranked list of the reasons customers cancel, each backed by counts
I can check.

Start from: the raw survey responses in exports/cancel_survey_q3.csv and
the account events for the 30 days before each cancellation. Do not use
earlier summaries or decks.

How: open-code the free-text responses into reasons, then count them. Split
the counts by churn cohort. For the top three reasons, compare the stated
reason with what the account events show, and say where they disagree.

Ask me first: which segment to focus on if the reasons differ by plan.

Done when: I get a table of reason, count and share, three verbatim quotes
per reason with row numbers, and a note on how many responses fit no
reason.
```

What did not get added: recommendations for fixing churn, a forecast, a dashboard. The user asked why.
