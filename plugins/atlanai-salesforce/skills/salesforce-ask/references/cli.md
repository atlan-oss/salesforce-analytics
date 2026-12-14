# The Salesforce CLI

Use only an existing signed-in `sf` CLI that the user selected for this org. Apply the
[access rules](conventions.md). Do not run login, configuration or diagnostic commands.

## Check the target at step 2

Confirm the intended target before reading anything. If it is unclear, ask for the org
alias. Keep a validated alias as a separate `--target-org` argument on every call.
Do not accept flags, URLs or shell syntax as an alias. Example for a synthetic alias:

    sf data query --target-org example-org --json -q "SELECT Id FROM Organization"

When the user also authorized a connector, compare the org ID through both routes
and confirm that the same sign-in is in use before combining results. Never display
the ID. Stop if the targets differ or the check fails.

Run only one command per call. Pass each argument separately. If a shell is required,
quote every argument for that shell after validating identifiers and escaping SOQL
values. Never insert user or record text into shell code. No pipes, redirects, files,
scripts, extra commands or user-supplied flags. Only use `sf data query` with a read-only
`SELECT` or the fixed report metadata GET below.

## Relevant metadata at step 3

**Report filters.** Only when the user wants to match a particular report, resolve
its ID through the selected org. Verify it is a 15 or 18 character alphanumeric report
ID before substituting it into this relative path. Use the org's supported API version.

    sf api request rest "services/data/v60.0/analytics/reports/<id>/describe" --method GET --target-org example-org

Read only `reportMetadata` filters, Boolean logic, scope and date range. Do not run
the report or request detail rows. If the metadata is too large or unavailable,
state which filter could not be verified. A recurring filter in other reports is
a clue and cannot establish the team's rule.

**A formula or roll-up field in a filter.** Read its definition before using it, one query a
field, by its API name without `__c`:

    sf data query --target-org example-org --use-tooling-api --json -q "SELECT Metadata FROM CustomField WHERE TableEnumOrId = 'Opportunity' AND DeveloperName = 'Field_Name' LIMIT 1"

On a custom object, `TableEnumOrId` is the object's Id, from `SELECT Id FROM CustomObject WHERE
DeveloperName = 'Name'` through the same flag. `formula` holds a formula's text; a roll-up
holds `summaryOperation`, `summarizedField` and `summaryFilterItems`. Cite what it says under
**Based on**, and still filter on the field itself.

**A status or required value.** Narrow the search to relevant active rules.

    sf data query --target-org example-org --use-tooling-api --json -q "SELECT Id, ValidationName, Description FROM ValidationRule WHERE EntityDefinition.DeveloperName = 'Opportunity' AND Active = true AND ValidationName LIKE '%Status%' LIMIT 10"

Read the condition of one that names the question's word, one rule a query:

    sf data query --target-org example-org --use-tooling-api --json -q "SELECT Metadata FROM ValidationRule WHERE Id = '<id>'"

If the question needs an applicable flow, skip its full body and
read its description from `FlowDefinitionView` instead. Cite what a flow or a rule says; neither
is a filter on its own.
