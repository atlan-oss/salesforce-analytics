# Run a pipeline review

Use for a manager's review, preparation for a sales meeting or a guided sample.
A specific question always takes priority. No meeting prompts on follow-ups.
Incomplete evidence takes priority over this format. See [gaps](#handle-incomplete-evidence).

## Build the meeting brief

1. **What is open?** Use the agreed close window and current open status. Count deals,
   count populated amounts and sum those amounts. Check the total independently.
   "My team" requires a verified team filter. Never call all visible records the team.
   Give an unweighted amount unless a different measure is requested or verified.
2. **What moved?** When asked, or when comparable snapshots are already in scope,
   compare the same close window, team, currency, measure and filters at two cutoffs.
   Show earlier amount, current amount and signed difference. Divide change by the
   earlier value only when positive. A rate change uses percentage points.
   Explain only changes supported by events. Match the net change and avoid
   counting one deal twice. A deal moved beyond the quarter can still be open.
   Without comparable history, give the current view and name the missing comparison.
   Never infer prior pipeline by filtering today's records on last week's close dates.
3. **Which deal needs a conversation?** For a review, use one observable signal,
   such as a close date this week with a missing next step. Prefer the largest known
   amount among comparable candidates when no priority was specified. Name the reason
   for the choice. A blank field isn't evidence of inactivity. Avoid risk scores,
   claims of likely loss and invented reasons. Ask about a specific buyer action.
   When only totals are available, ask about a group or a data gap, never invent a deal.

For live reads, use the [query guide](soql.md). Keep drill-downs bounded. A review can
use a single ordered lookup of the largest matching deal in scope, with only amount,
close date, an allowed deal label, owner and the specific signal needed. Keep raw notes,
personal details and identifiers out of the reply. Skip the lookup for totals alone.
A progress update on a long live review names one finished milestone, for example
“I have the quarter total. I’m checking the owner breakdown.”

## Show the brief

Use plain Markdown, one line for the source and close window, a bold headline and
one question the manager can read aloud. Put a material limitation beside the number
it affects. Use at most one small table when comparing groups. On a narrow screen,
use one short line per group if a table would wrap. No decorative gauges or color codes.
Use this four-line structure. Replace every placeholder with checked evidence.
Leave out unavailable movement. Limit the brief to 65 words. Do not append an
explanation, secondary opportunity, other KPI, or recap.

1. **Source · close window · snapshot date**
2. **Amount open across N deals**, previous amount and movement if verified.
3. **Based on** the key filter or driver and one observable reason for the priority.
4. **Ask [owner]** “One question about an action or decision?”

For a requested breakdown insert one table after the headline. On a follow-up answer
only the new question. Never imply a future meeting happened or infer an owner from a
region. For a 20-second readout, write 38 to 45 words. No analysis of the script.

## Handle incomplete evidence

Use at most three lines. Show the decision limit, evidence, and one check. Omit
discussion questions, tables and speculation. Examples of form, never source data:

- **Your figures · Target uncertain.** [Known sum] from [priced count] of [total] deals.
  The remaining deal needs at least [difference] to reach [target]. Check its amount.
- **Your figures · Totals differ.** The report shows [total] vs [owner subtotal].
  The gap is [count and amount]. Check both views use the same close dates and filters.

- **Missing amount.** Lead with the decision limit. “We can’t tell whether we hit the
  target yet.” Show known value and populated count out of all deals. If a supplied
  open-pipeline target exceeds the known sum, say how much the missing deals would
  need to contribute. Never call that a confirmed shortfall. Don't compare open
  pipeline with a bookings quota as if they measured the same thing.
- **Conflicting totals.** Give only the reported total, the subtotal and the difference
  in count and value. Describe it as an unexplained difference. It could be a filter
  mismatch. Never manufacture a balancing row, assume an unassigned rep, rank the
  partial list or attribute the difference to one deal. Check matching filters first.
- **No deals.** Give zero only after confirming a complete scoped count. A permission
  error, a missing field and an undefined rate each need different words. If all deal
  amounts are blank, state the count and that the amount is unknown.
- **No comparison.** Say which dated snapshot or tracked event is missing. Never
  blend supplied numbers, fictional examples and live results into one comparison.
