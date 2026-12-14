# Where rules live in Salesforce

Open this at step 3, before the first number. Every query here is a read. Send the ones a
question needs together in one turn, and swap `Opportunity` for the question's object. The
sections run in order of authority: when two disagree, the earlier one wins.

## Atlan Trident first

Only use Atlan Trident when the person has chosen it for the Salesforce connection or
for shared definitions. For a direct Salesforce connection alone, skip this section.

- Use `mcp__search_tools` with `query` set to "salesforce soql" for a Salesforce connection
  or "search metrics" for definitions. On the first search include a short `objective`.
  Reuse the returned session identifier as `session_id` on later calls. Use only a read
  tool with the returned name and schema through `mcp__call_read_tool`. Put `session_id`
  and a one-line `rationale` beside `name` and `arguments`.
- For shared metric searches send only the measure and general business terms. Exclude
  record values, personal details, IDs, query results and the raw question.
- `mcp__call_read_tool { "name": "extension__metric__search_metrics", "arguments": { "query":
  "<the measure and its business nouns>", "semantic": true, "include_definition": true,
  "definition_view": "compact", "definition_limit": 1 }, "session_id", "rationale" }`.
- A hit is a candidate, not an answer. Keep it only when its name or formula measures what
  the question asks. Sharing a word is not a match.

With no Atlan Trident tools, or no hit that measures it, go on to Salesforce. Do not ask the
person to connect anything for one question.

### A definition written for a warehouse copy

Most released metrics are written on a warehouse copy of Salesforce. The formula, the
mandatory filters and the grain still hold; only the names change:

| In the definition | In Salesforce |
|---|---|
| a loader's column, `STAGE_NAME`, `IS_CLOSED`, `OWNER_ID` | the field of the same words: `StageName`, `IsClosed`, `OwnerId` |
| a custom column ending `_C`, `MY_FIELD_C` | the custom field ending `__c`: `My_Field__c` |
| a join to a users or accounts table | the dot path: `Owner.Name`, `Account.Industry` |
| a column the warehouse model computes | no field of that name. Find the field it is built from by description, or compute it as [SOQL for analysis](soql.md) shows, and name the mapping under **Based on** |
| `CASE`, a ratio, a join between facts | the forms in [SOQL for analysis](soql.md) |

Confirm each mapped field exists with the field query below before using it. When a filter
has no counterpart in Salesforce, say so under **Good to know**; never drop it silently.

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

- `MeasureField` of an active type is a field the organisation forecasts on: the standard
  `Opportunity.Amount`, or a custom currency field. With two active types there are two
  measures: compute both, lead with the one whose label carries the question's word, and
  give the other under **Good to know**.
- The filter conditions are the records that forecast keeps or leaves out.
- No active type: forecasting is off and this level says nothing. Go on.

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
- In an org with several currencies (a record has `CurrencyIsoCode`), an aggregate returns
  the org's default currency. Say which currency the total is in.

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
- The connector cannot read the formula's expression. The field is the rule: filter on it
  (`WHERE Is_Qualified__c = true`) and name it under **Based on**. Never rebuild its logic
  from its label.
- A label can mislead. Select the field on two records and read what it yields before
  trusting it, and drop it when the values are not what the label says.
- A formula field filters but does not group. Count it with one query per value.

With the Salesforce CLI, read the formula's text first, as [the CLI](cli.md) shows.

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

A schema tool (`getObjectSchema`, a describe call) returns each field's description and help
text, and the object's child relationship names, at once. Use it for a narrow object. For
Account, Opportunity, Contact, Lead, Case or User it returns far more than a conversation
holds; when the host saved such a result to a file, search the file instead of reading it.

**Flows and validation rules** say what changes a record and what it must hold. The connector
reads each active flow's description:

    SELECT Label, Description, TriggerType FROM FlowDefinitionView WHERE IsActive = true AND TriggerObjectOrEventLabel = 'Opportunity'

With the Salesforce CLI, read the object's validation rules too, as [the CLI](cli.md) shows.
Cite what a flow or a rule says; neither is a filter on its own.

## Values in use

Filter only on values the data holds. One grouped count gives them, with their weight:

```sql
SELECT Type, COUNT(Id) n FROM Opportunity GROUP BY Type ORDER BY COUNT(Id) DESC
```

- A multi-select picklist filters with `INCLUDES ('Value')`, not `=`.
- A text field holds names too: the same grouped count shows them.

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

With the Salesforce CLI, a report's filters are readable: [the CLI](cli.md) says which
reports to run and which of their filters count.

## When no place states the rule

- Say it: "Not defined in Salesforce: I read <word> as <reading>." Take the question's
  words as written on standard fields.
- Add no filter of your own. Records are left out only by the question's words or by a
  rule read above, never because a name or a value looks like a test, a duplicate or
  another kind of record.
- Two candidate fields and nothing to choose between them: give both totals, and how many
  records hold each (`SELECT COUNT(Id) total, COUNT(Amount) a, COUNT(My_Field__c) b FROM
  Opportunity WHERE IsClosed = false`).
- A field another tool writes (a marketing or sales-engagement tool's own fields, its
  logged emails and calls) often keeps one event per record, the first or the latest. A
  count from it is a floor: say so.
