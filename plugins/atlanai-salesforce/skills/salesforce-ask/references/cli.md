# The Salesforce CLI

Use an existing, signed-in Salesforce CLI (`sf`) only with the user's approval for the
intended org. It can read report filters, formulas, roll-ups and validation rules when
the connector lacks them. With no connector, the CLI can run the queries itself.

## Check it once, at step 2

Check that the CLI targets the requested org before reading business data. When the user
specified an org alias, pass it as a separate `--target-org` argument on every call.

    sf data query --json -q "SELECT Id FROM Organization"

When also using a connector, run the same query through it. Use the CLI only if both
return the same Id and the user has confirmed the same sign-in. Otherwise stay with
the connector. If the CLI is the only route and its target is unclear, ask first.

Pass SOQL to `sf data query --json -q` as one argument, adding `--use-tooling-api` for
Tooling reads. Prefer an argument array. If a shell is necessary, quote each argument
for that shell after escaping SOQL values. Never interpolate user or record text into
shell code. Use only 15 or 18 character alphanumeric Salesforce IDs in paths.

Run one `sf` command per call, written as below: `sf data query`, or `sf api request rest`
with no method flag, and no pipe, redirect or second command. Never run a command that
prints credentials or changes the org.

## At step 3, every time

**Reports.** Take the question's measure word and each population word (pipeline, bookings,
churn, a segment's name). Search report names for each with the query tool, as
[where rules live](definitions.md) shows under **What people already look at**, then run the
three run most recently, by `Id` and without their rows, whenever the search returns any: a
report's filters carry the rule, its name does not.

    sf api request rest "services/data/v60.0/analytics/reports/<id>?includeDetails=false"

Read `reportMetadata`: `reportFilters`, `reportBooleanFilter` and `standardDateFilter`. Never
call a report's `/describe`: it runs to megabytes.

- A filter two of them share, on a field the question's words and the levels above leave
  open (often a type or a status), is the team's rule for the word: apply it, and name the
  reports under **Based on**.
- A filter only one of them has is one team's view: give the figure with it under **Good to
  know** when it differs.
- Never apply a report's filter on owners, teams or dates: the question sets its own window
  and population.

**A formula or roll-up field in a filter.** Read its definition before using it, one query a
field, by its API name without `__c`:

    sf data query --use-tooling-api --json -q "SELECT Metadata FROM CustomField WHERE TableEnumOrId = 'Opportunity' AND DeveloperName = 'Field_Name' LIMIT 1"

On a custom object, `TableEnumOrId` is the object's Id, from `SELECT Id FROM CustomObject WHERE
DeveloperName = 'Name'` through the same flag. `formula` holds a formula's text; a roll-up
holds `summaryOperation`, `summarizedField` and `summaryFilterItems`. Cite what it says under
**Based on**, and still filter on the field itself.

**A status or a required value in the question.** The object's active validation rules and
the message a person sees:

    sf data query --use-tooling-api --json -q "SELECT Id, ValidationName, Description, ErrorMessage FROM ValidationRule WHERE EntityDefinition.DeveloperName = 'Opportunity' AND Active = true"

Read the condition of one that names the question's word, one rule a query:

    sf data query --use-tooling-api --json -q "SELECT Metadata FROM ValidationRule WHERE Id = '<id>'"

A flow's steps come back through the same flag but run to tens of thousands of characters:
read its description from `FlowDefinitionView` instead. Cite what a flow or a rule says; neither
is a filter on its own.
