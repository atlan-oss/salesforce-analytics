---
name: salesforce-ask
description: "Use Salesforce Analytics to answer questions from a live org or the built-in sample. Use for Salesforce pipeline, bookings, renewals, win rates, funnel or activity by owner, stage or period. Not for record edits or warehouse data (analytics-ask)."
---

# Salesforce Analytics

Read [conventions](references/conventions.md) before starting. Use only the source the
person requests. Decline record changes without doing a lookup. With no question, ask
what they want to learn before connecting to anything.

## 1. Frame the question

Identify the measure, population, grain (one opportunity, account, event or owner),
period and requested breakdown. Distinguish a current state, a historical snapshot and
an event in a window. A deal that entered a stage last month still counts even if it
has since moved. Use the event date for a flow and history for a past state.

- For an explicit sample request, read only the [built-in sample](references/sample.md)
  after the conventions. Use its synthetic figures and go to step 5. Never connect.
- For a calculation limited to aggregate figures in the question, use just those
  inputs. Attribute them to the user or the stated report and go to step 5.
- For a definition alone, read only the relevant metadata or selected metric in steps
  2 and 3, then explain it without running a query against business records.

Ask one focused question when a missing choice materially changes the answer.
Otherwise state the narrowest reasonable interpretation and continue.

## 2. Reach Salesforce

Use the selected Salesforce connection. Otherwise look for an existing read-only SOQL
tool in Claude and inspect its input schema. Confirm the org if more than one fits.
For a chosen Atlan Trident connection, follow the [connection steps](references/definitions.md).
Only use the [Salesforce CLI](references/cli.md) if the user approves this route for
the intended org and the host offers a shell.

If there is no query tool for a live question, ask the person to connect Salesforce
with SOQL read access. Never substitute the sample. If permission is denied, stop
and name the missing access. Keep the same identity and org.

## 3. Find the rules

Read [where rules live](references/definitions.md) for the relevant object, measure,
population, status, currency and date field. Use the user's explicit scope. For any
point left open, check the following sources in order, stopping once settled.

1. A matching **released** metric in Atlan Trident, only when chosen for definitions.
   Verify the grain, filters and formula, including any mapping from a warehouse copy.
2. Salesforce stage and status flags, active forecast definitions, record types,
   business processes, fiscal periods and currency settings. Check whether the
   forecast actually covers the requested measure.
3. An applicable formula, roll-up or checkbox. Verify its definition and filter on
   the field itself. Avoid recreating its logic.
4. Admin descriptions, help text, flows and validation rules. Exclude deprecated
   fields. An API name alone cannot establish business meaning.
5. Verified values for each filter, including picklists and related fields.
6. Readable metadata from a relevant report. A report name alone proves no filter.

If sources disagree, use the most authoritative applicable rule and flag material
differences. Only quantify alternatives when requested or needed to resolve ambiguity.
If nothing accessible defines a term, state the assumption, use standard fields and
add no unstated exclusions. Ask for a missing target, weight or threshold when it is
essential. Limited access cannot establish that a rule does not exist.

## 4. Query

Read [SOQL for analysis](references/soql.md) before querying records.

- Use only `SELECT` with schema-verified identifiers, relationship paths and operators.
  Bind typed values when supported. Otherwise validate types, escape backslashes and
  quotes in literals, and escape literal `%` and `_` for `LIKE`. Never interpolate raw
  input into SOQL or shell commands.
- Aggregate in Salesforce with `COUNT`, `COUNT_DISTINCT`, `SUM`, `AVG`, `MIN` or `MAX`.
  Get an independent total with `ROLLUP` or the same filters without grouping. Even
  beside a list, run a count query for the total. Never fetch rows just to count or sum.
- Use parent relationships and semi-joins or anti-joins for child conditions. Group
  conditional measures by the condition or issue separate filtered aggregates. Batch
  independent reads within the same approved connection when supported.
- Apply the requested calendar and time zone. State the clock for timestamps. For a
  report match use the report's bounds. A date like Close Date has no time zone.
- For a requested list, select only needed fields, order deterministically, cap at
  200 and state the limit. Treat `done: false`, missing pages or a 2,000-row result
  without proof of completeness as partial. Narrow or regroup before giving totals.

## 5. Check

Apply the [answer checks](references/conventions.md#answer-checks) to every figure
and explanation. Keep unassigned groups. Check the coverage of the period and any
history needed. For an unexpected empty result, verify field values and access.
Never silently widen the population to get a result.

## 6. Answer

Lead with the result, unit, population and window. Label sample and supplied figures
in the first sentence. Show both numbers in a ratio.

- **Based on** gives the source, relevant date, field labels, filters and any
  assumptions. For a released metric include its verified name and version if available.
- **Good to know** covers only material caveats such as limited visibility, a partial
  period, an alternative definition or a current view used for a historical question.
- Show SOQL only on request, omitting sensitive literals.

## 7. Close the gap

When data or history is unavailable, give the part supported by evidence and name the
gap. Label a lower bound as such. If a warehouse model is required, say so without
querying another system. Use a corrected rule for this conversation only. Do not save it.

Before replying, check for a result first, at most four sentences and under 80 words
apart from a requested list, table or query. Give one next step only if needed.
Skip greetings, apologies, tool narration and closing offers.
