# SOQL for analysis

Use this at step 4 for live reads. Follow the [access rules](conventions.md).
The examples illustrate syntax. Verify identifiers, fields, values and filters
for the requested scope before running a query. Replace example limits and dates
as needed. A top list never establishes a complete total.

## What a query can do

```sql
SELECT StageName, Owner.Name, COUNT(Id) n, SUM(Amount) total, COUNT_DISTINCT(AccountId) accounts
FROM Opportunity
WHERE IsClosed = false AND CloseDate = THIS_FISCAL_QUARTER
GROUP BY StageName, Owner.Name
HAVING COUNT(Id) >= 3
ORDER BY SUM(Amount) DESC
LIMIT 50
```

- Aggregates: `COUNT(Id)`, `COUNT(field)` (records holding a value), `COUNT_DISTINCT`,
  `SUM`, `AVG`, `MIN`, `MAX`. An alias follows the expression with no `AS`. `ORDER BY` and
  `HAVING` take the expression again, never the alias.
- A parent's field is a dot path, up to five levels, in `SELECT`, `WHERE` and `GROUP BY`:
  `Account.Industry`, `Owner.Manager.Name`. A custom lookup's path ends `__r`.
- `GROUP BY ROLLUP(a, b)` adds subtotals and a grand total in the same result: use it to
  check that a breakdown adds up.
- Check `IsApiGroupable` on `FieldDefinition` before grouping. Wrap timestamps
  in the appropriate date function.
- A grouped result returns at most 2,000 groups and has no next page. Narrow the filter or
  take a coarser grain.

## Joins

SOQL joins only along relationships the schema defines, and only on their keys. Start from
the object that holds the key you need and let the query do the join. Never copy ids from
one result into the next query: it is slow, easy to get wrong, and a long list fails with
`414`.

| The question needs | Send |
|---|---|
| a parent's field on each record, or a breakdown by it | the dot path, up to five levels, in `SELECT`, `WHERE` and `GROUP BY`: `SELECT Account.Industry, COUNT(Id) FROM Opportunity GROUP BY Account.Industry`. A record with no parent stays, in a group of its own; a filter on the path drops it |
| parents with a child that meets a condition | a semi-join: `SELECT COUNT(Id) FROM Account WHERE Id IN (SELECT AccountId FROM Opportunity WHERE IsWon = true)` |
| parents with no such child | an anti-join: the same with `NOT IN` |
| two facts true of one record, in any order | two semi-joins, or one of each kind: `WHERE Id IN (...) AND Id NOT IN (...)` |
| records whose sibling meets a condition | a semi-join on the shared parent's key: `SELECT COUNT(Id) FROM Opportunity WHERE AccountId IN (SELECT AccountId FROM Contact WHERE Department = 'Finance')` |
| three objects at once | start from the middle one, with a semi-join to each side: `SELECT COUNT_DISTINCT(AccountId) FROM Contact WHERE Id IN (SELECT ContactId FROM CampaignMember WHERE Campaign.Type = 'Webinar') AND AccountId IN (SELECT AccountId FROM Opportunity WHERE IsClosed = false)` |
| a count per parent of its children | query the child and `GROUP BY` the parent's id; `HAVING COUNT(Id) >= 3` keeps the parents with enough |
| each parent with its child rows, when a list is the answer | a nested `SELECT` on the child relationship's name: `SELECT Name, (SELECT Name, StageName FROM Opportunities WHERE IsClosed = false) FROM Account WHERE Id IN (SELECT AccountId FROM Opportunity WHERE IsClosed = false) LIMIT 50` |
| a field of whatever an activity points at | `What.Type` and `Who.Type` filter and group; `TYPEOF What WHEN Opportunity THEN StageName WHEN Account THEN Industry END` selects by type. `Task.AccountId` is a plain lookup: `GROUP BY Account.Type` works from `Task` |
| a change joined to its record | a history object carries the parent's path: `SELECT Opportunity.Type, COUNT_DISTINCT(OpportunityId) FROM OpportunityHistory WHERE CreatedDate = LAST_N_DAYS:30 GROUP BY Opportunity.Type` |

What each form refuses:

- **Semi-joins and anti-joins.** Two to a query, never under `OR`. The left side is an id
  or lookup field of the main object itself, never a dot path: start from the object that
  holds that key. The subquery reads another object than the main query, selects one id or
  lookup field, and takes no `GROUP BY`, `ORDER BY` or `LIMIT`, and no semi-join of its
  own: write the inner condition as a dot path (`WHERE Account.Type = 'Customer'`). `Task`
  and `Event` cannot be its object: start from the activity, and reach the record by dot
  path or by a semi-join on `WhoId` or `WhatId`.
- **A nested `SELECT`.** Rows only. It takes no aggregate, and the outer query can neither
  aggregate nor group. Use it for a list, never for a count.
- **Relationship names.** A standard child relationship is the plural (`Opportunities`,
  `Contacts`, `Cases`); a custom one ends `__r`. Look them up, do not guess: `SELECT
  ChildSobjectId, FieldId, RelationshipName FROM RelationshipDomain WHERE ParentSobjectId =
  'Account' AND ChildSobjectId IN ('Opportunity', 'Contact')`. The schema tool lists them
  as `childRelationships`.

What no join can do: compare two fields (`WHERE` takes a literal, never another field),
join on a date or a range, or join two aggregated sides. For one fact followed by another
within some days:

1. Count the records that hold both facts inside one window, with two semi-joins. That is
   exact when the order does not matter, and an upper bound when it does.
2. For a first-to-first comparison, query the minimum event date per key on each
   side. This cannot settle whether any later event formed a matching pair. If a
   precise match needs broader history than can be safely queried, give only the
   verified bound and explain the missing evidence.

## What else SOQL lacks

| A question needs | Send |
|---|---|
| `CASE`, a conditional sum | put the condition's field in `GROUP BY`, or send one filtered query per branch, together |
| a ratio, a share, a rate | both aggregates, then divide if the denominator is known and nonzero |
| distinct values | `GROUP BY` the field, or `COUNT_DISTINCT` |
| a difference between two dates, a duration | a verified duration field, or both dates for a small requested set |
| a running total, a rank, period over period | the complete grouped series at the requested grain |

Calculate from returned totals in the conversation. Show the inputs. If the result
needs more than can be checked reliably, state the limitation. Do not send data to
a separate calculator or run arbitrary code.

## Dates and time zones

- A date field compares to `2026-10-01`. A date-time field compares to
  `2026-10-01T00:00:00Z`, or with an offset such as `+05:30`. No quotes on either.
- Literals: `TODAY`, `LAST_N_DAYS:30`, `THIS_MONTH`, `LAST_MONTH`, `THIS_QUARTER`,
  `THIS_FISCAL_QUARTER`, `LAST_FISCAL_QUARTER`, `THIS_FISCAL_YEAR`, `N_DAYS_AGO:7`.
  `LAST_N_DAYS:n` includes today. `LAST_N_WEEKS`, quarters and years leave the current one
  out.
- Group by period with `CALENDAR_YEAR`, `CALENDAR_QUARTER`, `CALENDAR_MONTH`, `DAY_ONLY`,
  and the `FISCAL_` forms. The same expression goes in `SELECT` and `GROUP BY`.
- **Two clocks.** A date-time field such as `CreatedDate` can be counted in UTC days or in
  the signed-in person's days, and the two differ at a window's edges, by a few records in
  most windows.
  - UTC days are the same for every person and for a warehouse copy of Salesforce. Filter
    with `DAY_ONLY(CreatedDate) >= 2026-10-01 AND DAY_ONLY(CreatedDate) <= 2026-11-06` or with
    bounds ending in `Z`, and group with the date functions as they are.
  - The person's days are what a Salesforce report shows them. Filter with
    `DAY_ONLY(convertTimezone(CreatedDate))` in the same way, or with a literal such as
    `LAST_MONTH`, and wrap the field in `convertTimezone()` inside any date function.
  - Use the requested clock. For a report match use the report's time zone. If neither
    is specified, state the clock used. Compare clocks only if a boundary matters.
  - A date field such as `CloseDate` has no zone. Verify how a formula that turns
    a timestamp into a date handles time zones before relying on it.
- **Weeks.** `WEEK_IN_YEAR` counts seven-day blocks from 1 January, not calendar weeks. For
  weeks that start on a Monday or a Sunday, group by `DAY_ONLY(field)` and combine only
  additive daily aggregates. A distinct count cannot be added up across days: send one query per week,
  together.
- With custom fiscal years, the `FISCAL_` functions fail. Read the period's dates from
  `Period` and send them as bounds.

## A past state

Live records hold today's value. For a value as of a date, or the day something changed:

- **A date the org stamps.** Many orgs keep a date field per stage or milestone, filled by
  automation. Find it by description as [where definitions live](definitions.md) shows. It
  is the cheapest route: one filter on a date field.
- **`OpportunityHistory`** holds one row for each change of stage, amount, probability or
  close date, with the values after the change. `StageName` filters and groups here. The
  first day in a stage:

  ```sql
  SELECT OpportunityId, MIN(CreatedDate) first_seen FROM OpportunityHistory
  WHERE StageName = 'Negotiation' GROUP BY OpportunityId
  HAVING MIN(CreatedDate) >= 2026-10-01T00:00:00Z
  ```

  For an as-of question, use a snapshot or the last known value at the cutoff
  for each record in a bounded set. Verify history covers the whole population.
- **Field history** (`OpportunityFieldHistory`, `AccountHistory`, `CaseHistory`,
  `MyObject__History`) holds `Field`, `OldValue`, `NewValue` and `CreatedDate` for tracked
  fields only. Filter on `Field` and the date; `OldValue` and `NewValue` cannot be filtered
  or grouped, so read them from the rows. Count changes with `COUNT(Id)`, changed records
  with `COUNT_DISTINCT(OpportunityId)`. Check when tracking started and what history remains available.
- **A snapshot object.** An org that reports on history often fills a custom object on a
  schedule. Its name and description say so; a search of the object index for "snapshot"
  finds it.

## Activities

`Task` and `Event` are the largest objects in most orgs. Always bound them by date and by
`TaskSubtype` (`Email`, `Call`, `Task`) or owner. `WhatId` and `WhoId` point at several
objects: filter or group with `What.Type`. `Task.AccountId` gives the account without a
join. Check whether archived activities are excluded before claiming completeness.

**People reached, split by a field of the person.** `Who` gives only `Who.Type` and
`Who.Name`, so an activity query cannot group by a contact's own field. Keep the activity
as the main object and put the person's filter in a semi-join, one query per value, sent
together:

```sql
SELECT COUNT_DISTINCT(WhoId) n FROM Task
WHERE ActivityDate >= 2026-04-30 AND ActivityDate <= 2026-05-10 AND TaskSubtype = 'Email'
  AND WhoId IN (SELECT Id FROM Contact WHERE Department = 'Finance' AND Account.Type = 'Customer')
```

For a total across the values, send the query once more with every value in one `IN (...)`.
Sum group counts only if the groups are disjoint. A
second semi-join on the same `WhoId` adds a second fact about the person.

Few orgs mark a logged email as sent or received. Unless a field or a subject prefix does,
say that a count of outbound emails includes replies.

## Rows, when a list is the answer

- A result carries at most 2,000 records. `done: false` means more exist; most connectors
  cannot fetch the next page. Add filters, or aggregate.
- Select only the fields the answer shows. `LIMIT` a list at 200 or less, with `ORDER BY`.
- Never select every field of a wide object to look around.

## When a query fails

| The error says | Do this |
|---|---|
| `No such column` | The field is misspelled, lives on another object, or this sign-in may not read it. Check `FieldDefinition`; if it exists, say the person lacks access to it |
| `No such column` on an alias in `ORDER BY` | Repeat the aggregate expression |
| `sObject type … is not supported` | The object is not readable here (validation rules, flows and other setup objects are not). Say what cannot be read |
| `field … can not be filtered` or `grouped` | A formula, long text or multi-select field. Filter on it and send one query per value, or pick another field |
| `Nesting of semi join sub-selects is not supported` | Write the inner semi-join as a dot-path filter in the subquery |
| `only aggregate expressions use field aliasing` | Drop the alias from a plain field. Only an aggregate, or a field in `GROUP BY`, takes one |
| `a filter on a reified column is required` | A setup object needs its object filter (`EntityDefinition.QualifiedApiName = '…'`). Add it |
| `does not support search` | A text search cannot read that object. Use a `LIKE` filter in SOQL |
| `Disjunctions not supported` | On setup objects such as `FieldDefinition`, `OR` joins conditions on one field only. Send one query per field |
| `not supported for semi join inner selects` | `Task` and `Event` cannot sit inside a semi-join. Query the activity itself, grouped or filtered by its record's fields |
| `Maximum 2 semi join sub-selects` | Keep two, and move the third condition to a dot-path filter or a second query |
| `Semi join sub-selects are not allowed with the 'OR' operator` | Send one query per branch and add the counts only when no record can be in both |
| `cannot have more than one level of relationships` | A semi-join's left side took a dot path. Start from the object that holds that key |
| `The inner and outer selects should not be on the same object type` | Start the main query from the other object |
| `Grouped query cannot use child relationships` | Drop the nested `SELECT`; count from the child object, grouped by the parent's id |
| `414`, URI too long | The query text is too long, most often a list of ids in `IN`. Replace the list with a semi-join |
| `MALFORMED_QUERY` near a date | A date-time needs its time part; a date function cannot compare to a literal such as `THIS_MONTH` |
| `OPERATION_TOO_LARGE`, `QUERY_TIMEOUT` | Too many rows to check. Partition the requested scope and reconcile all parts, or ask before narrowing |
| An unexpected empty result | Check the scope, fields, values and access before calling it zero |

Records this sign-in may not see are left out without an error. A total is this person's
view; say so when the person asks why a number differs from a colleague's.
