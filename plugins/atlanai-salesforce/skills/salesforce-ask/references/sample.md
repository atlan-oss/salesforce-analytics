# A quarter-end pipeline review

This is the built-in fictional sample. Stop here and return to the pending live question if the user did
not explicitly choose the sample or continue it. No org, sign-in, shell or external lookup is needed. Label every
reply **Sample**. "Now" in this exercise means March 24, 2026, not the system date.

## Open pipeline

Calendar Q1 covers January 1 through March 31, 2026. Include open opportunities whose
Close Date falls in that quarter at the indicated snapshot. Amounts are unweighted USD.
These are fictional deal labels and rep aliases.

| Deal | Owner | Region | USD | Stage | Close date | Next step on March 24 |
|---|---|---|---:|---|---|---|
| Cedar expansion | Kai | West | 60000 | Negotiation | Mar 27 | None recorded |
| Maple renewal | Jo | East | 55000 | Contract review | Mar 30 | Procurement call Mar 25 |
| Birch pilot | Sam | East | 35000 | Proposal | Mar 31 | Scope review Mar 26 |

## What changed

| Snapshot | East USD | West USD | Q1 open USD | Open deals |
|---|---:|---:|---:|---:|
| Mar 17 | 115000 | 60000 | 175000 | 4 |
| Mar 24 | 90000 | 60000 | 150000 | 3 |

The three current deals had the same amounts, owners and Q1 close dates on March 17.
Maple is the only renewal. All other open deals in both snapshots are non-renewals.
The only movement was **Pine rollout** in East, worth $25,000. Its Close Date moved
from March 31 to April 10 between the two snapshots. It remains open outside Q1.
Neither its owner nor the reason for the move is known. Never infer an owner from region.
There is no other time series.

## Regional checks and outcomes on March 24

| Region | Open count | Open amount (USD) | Closed won | Closed lost |
|---|---:|---:|---:|---:|
| East | 2 | 90000 | 2 | 1 |
| West | 1 | 60000 | 0 | 2 |

All closed deals have a Q1 2026 Close Date on or before March 24.
The independent totals are 3 open opportunities worth USD 150,000 and 5 closed
opportunities, including 2 wins. For win rate by count, divide wins by closed deals.
Owner detail is available only for open Q1 deals. No quota, probability, account,
activity history, closed amounts or earlier win rates are recorded.

## First sample answer

For option 1 or a sample review with no extra filters, use this brief verbatim.
For a regional split insert only the East and West rows with count and USD between
the headline and **Based on**. Even if asked what to ask the team, stop after Kai's
question. No second prompt, disclaimer or additional reps. For other questions use
the data above.

**Sample · Q1 2026 · March 24**

**$150,000 open across 3 deals**, down $25,000 from $175,000 on March 17.
Pine rollout moved to April and remains open.

**Based on** Q1 close dates and unweighted USD. Cedar expansion is the largest deal
at $60,000 and has no next step recorded.

**Ask Kai** “Cedar closes March 27. What has the buyer agreed to do next?”

## Follow-ups

Answer only the new question in one or two lines. Use the sample label. A rate
needs only its numerator and denominator. Only show a table if the new question
asks for a split. Example for a week-over-week question:

**Sample · Q1 2026** Open pipeline fell **$25,000**, from $175,000 to $150,000.
Pine rollout moved to April 10 and remains open.

A blank Next Step says nothing about unlogged activity or the likelihood of closing.
Never recommend using these figures for a live meeting. For anything missing, state
the gap and stay in the sample. Follow the [review guide](pipeline-review.md) for
a new scope, a requested priority or a spoken readout.
