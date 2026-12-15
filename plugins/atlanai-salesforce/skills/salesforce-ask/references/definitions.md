# Where rules live in Salesforce

Use these reads in the order in step 3. Choose only the ones needed for this question
and substitute verified object and field names. Each query is an example. Apply the
[access rules](conventions.md) and the value checks in step 4 to metadata queries too.

## Atlan Trident first

Skip this section for direct Salesforce access alone. Use only the function the user
chose, either a Salesforce connection through Trident, shared definitions, or both.

- In search mode call `mcp__search_tools` with a brief, generic `objective` and
  `query` of "salesforce soql" or "search metrics". Wait for its `mcp_session_id`.
  Pass that value as `session_id` with a short `rationale` on later calls. For a read,
  use the returned tool name and schema through `mcp__call_read_tool`. Keep
  `session_id` and `rationale` beside `name` and `arguments`. In full mode, initialise
  via `mcp__initialise` with the objective and rationale, then use only direct read
  tools with this session ID. Never route a refusal through a write tool.
- For shared definitions, use generic measure terms alone. Exclude the raw question,
  names of individuals or customers, record IDs and results. In the selected workspace
  use `extension__metric__search_metrics` if available, with `query`, `semantic: true`,
  `include_definition: true`, `definition_view: compact` and `definition_limit: 1`.
- Keep only a released definition that matches the requested measure and population.
  If the selected result lacks its definition, read it by its exact `name` and the
  `workspace_id` from that result. Check the release and formula before citing it.
  If two workspaces fit, ask which to use. Never pass credentials to a tool.

If a requested metric cannot be verified, say so. Use accessible Salesforce rules
only for an approved Salesforce question. A request for a shared definition alone
does not authorize a Salesforce read.

### A definition written for a warehouse copy

Check the original grain, joins, filters, time window and formula. Treat warehouse
names as clues. For example, `IS_CLOSED` might map to `IsClosed`, a field ending in
`_C` to a custom field ending in `__c`, and an owner join to the `Owner` relationship.
Verify each field against Salesforce metadata. Check that the relationship preserves
the population and that the transformations can be reproduced with
[SOQL](soql.md). If a mandatory rule cannot be applied, disclose the gap and
do not present the result as the released metric.

## What Salesforce computes with

Salesforce's own configuration is a rule nobody has to write down: the platform uses it to
close a record, to forecast and to date a quarter.

**Stage and status tables** hold what open, closed and won mean:

```sql
SELECT MasterLabel, IsClosed, IsWon, ForecastCategoryName, Description
FROM OpportunityStage WHERE IsActive = true ORDER BY SortOrder
```

- Open is `IsClosed = false`; won is `IsWon = true`; lost is closed and not won. Read them;
  never infer them from a stage's name.
- `ForecastCategoryName` is where a stage's records sit in the forecast, and `Omitted` is
  outside every forecast. `SortOrder` is the order of the stages.
- Inactive stages still label old records. Drop `IsActive = true` when a stage filter finds
  nothing, and before comparing across years.
- The same shape answers for other objects: `CaseStatus` (`IsClosed`), `LeadStatus`
  (`IsConverted`), `TaskStatus` (`IsClosed`) and, per campaign, `CampaignMemberStatus`
  (`Label`, `HasResponded`).

**The forecast setup**, when forecasting is on, names the field the organisation measures
revenue on, the date it forecasts by and the records it counts:

```sql
SELECT ForecastingType.MasterLabel, ForecastingSourceDefinition.SourceObject,
  ForecastingSourceDefinition.MeasureField, ForecastingSourceDefinition.DateField,
  ForecastingSourceDefinition.CategoryField
FROM ForecastingTypeSource WHERE ForecastingType.IsActive = true
```

```sql
SELECT ForecastingFilter.ForecastingTypeId, FieldName, Operation, Value
FROM ForecastingFilterCondition
```

- `MeasureField` identifies the amount used by that forecast. Match the active
  type to the question and read its own filter conditions. If multiple types fit and
  the choice changes the answer, clarify which one applies.
- No visible active type gives no evidence for a forecast rule. Check the next source.

**Record types and processes** split one object into kinds of record:

```sql
SELECT Name, DeveloperName, Description FROM RecordType
WHERE SobjectType = 'Opportunity' AND IsActive = true
```

`SELECT Name, Description FROM BusinessProcess WHERE TableEnumOrId = 'Opportunity'` lists
the sales processes behind them.

**Calendar, time zone and currency**, read once when a question names a quarter, a fiscal
year or money:

```sql
SELECT FiscalYearStartMonth, TimeZoneSidKey, DefaultLocaleSidKey FROM Organization
```

- A fiscal year that does not start in January moves every quarter. Use the `FISCAL_`
  functions and literals, or read the quarter's own dates: `SELECT Number, StartDate, EndDate
  FROM Period WHERE Type = 'Quarter' AND StartDate <= TODAY AND EndDate >= TODAY`.
- For multiple currencies, check the unit of the aggregate and its conversion basis.
  State the currency. Keep separate totals when no common currency is verified.

## A field that carries the rule

An admin who wants a rule applied the same way everywhere builds it into a field: a formula,
a roll-up or a checkbox that automation sets. Find one by the question's word:

```sql
SELECT QualifiedApiName, Label, DataType, Description FROM FieldDefinition
WHERE EntityDefinition.QualifiedApiName = 'Opportunity'
  AND IsCalculated = true AND Label LIKE '%renewal%' LIMIT 25
```

- `DataType` reads `Formula (Checkbox)`, `Formula (Currency)` or `Roll-Up Summary (SUM
  <child>)`. Drop `IsCalculated = true` to include checkboxes and dates that a flow fills.
- Prefer a verified formula or field description. If the expression is hidden,
  say which field you used and what remains unverified. A label or a few observed
  values cannot establish the rule. Filter on the field itself when supported.
- Check `IsApiFilterable` and `IsApiGroupable` before filtering or grouping.
  Use the [CLI](cli.md) for a formula definition only when the user chose it.

## What an admin wrote

Admins write what a field means in its description and its help text. Query them for the
measure's nouns, on one object at a time. One label query and one description query per object
carry every noun:

```sql
SELECT QualifiedApiName, Label, DataType, Description
FROM FieldDefinition
WHERE EntityDefinition.QualifiedApiName = 'Opportunity'
  AND (Label LIKE '%revenue%' OR Label LIKE '%amount%')
LIMIT 25
```

- The object filter is required. `LIKE` ignores case and matches inside words, so `%age%`
  also returns "Stage": use whole nouns.
- `OR` joins conditions on one field only. Search labels in one query and descriptions
  (`Description LIKE '%forecast%'`) in a second, sent together. Label and description under
  one `OR` fails with `Disjunctions not supported`.
- To read the definitions of fields you can already name, filter on
  `QualifiedApiName IN ('Amount', 'My_Field__c')`.
- Help text is on `EntityParticle`, with the same filters: `SELECT QualifiedApiName,
  InlineHelpText FROM EntityParticle WHERE EntityDefinition.QualifiedApiName = 'Opportunity'
  AND InlineHelpText != null AND Label LIKE '%revenue%'`.
- `IsFieldHistoryTracked`, `IsApiGroupable` and `IsApiFilterable` on `FieldDefinition` say
  whether a field has history and whether SOQL can group or filter on it.
- A description that says a field holds different things for different kinds of record
  splits the measure: break the total down by that kind, and do not add across it.

Use a schema tool only for a narrow object or selected fields. If its response is too
large, narrow the metadata query. Never search a local file or expand the scope.

**Flows and validation rules** say what changes a record and what it must hold. The connector
reads each active flow's description:

    SELECT Label, Description, TriggerType FROM FlowDefinitionView WHERE IsActive = true AND TriggerObjectOrEventLabel = 'Opportunity'

For a relevant validation rule, follow [the CLI](cli.md) only on the selected CLI
route. A flow or validation rule can help explain a field but is not itself a filter.

## Values in use

Filter only on values the data holds. One grouped count gives them, with their weight:

```sql
SELECT Type, COUNT(Id) n FROM Opportunity GROUP BY Type ORDER BY COUNT(Id) DESC
```

- A multi-select picklist filters with `INCLUDES ('Value')`, not `=`.
- Avoid enumerating names or free text. Check only the requested value.

**A name that is a value.** A name in the question that matches no field's label is often
one value of a picklist. Search the values on each object in play, one query per object,
sent together:

```sql
SELECT EntityParticle.QualifiedApiName, Label FROM PicklistValueInfo
WHERE EntityParticle.EntityDefinition.QualifiedApiName = 'Account'
  AND Label LIKE '%<the name>%' AND IsActive = true LIMIT 20
```

- The object filter is required: Salesforce refuses a value search across every object.
- The result names the field that holds the value. Filter on it and count first: a value
  on no record is not the population.
- A value that says what the question says outranks a score or rating field with a similar
  name. A score has no cutoff unless a description gives one.
- A parent's value filters its children by dot path (`Account.My_Field__c` from Contact or
  Opportunity).

## What people already look at

Report and dashboard names show the words a team uses for a measure, and which are in use:

```sql
SELECT Id, Name, Description, FolderName, LastRunDate FROM Report
WHERE Name LIKE '%<the measure>%' AND LastRunDate = LAST_N_DAYS:90
ORDER BY LastRunDate DESC LIMIT 10
```

SOQL does not return a report's filters, so a name alone is vocabulary, not a rule: never
say an answer matches a report you could not read.

When matching a specific report, use its readable metadata through the chosen
connection. [The CLI guide](cli.md) covers a read without running the report.

## When no place states the rule

- Say which rule you could not verify and how you interpreted the term.
- Add no filter of your own. Records are left out only by the question's words or by a
  rule read above, never because a name or a value looks like a test, a duplicate or
  another kind of record.
- If competing fields give materially different readings, ask which to use.
- A field another tool writes (a marketing or sales-engagement tool's own fields, its
  logged emails and calls) often keeps one event per record, the first or the latest. A
  count from it is a floor: say so.
