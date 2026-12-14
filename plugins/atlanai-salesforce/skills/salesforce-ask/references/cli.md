# Salesforce CLI

Use only when the user selects this route. Follow [guided setup](onboarding.md)
and the [access rules](conventions.md). If the user says the CLI is missing,
give only the installer step below and wait for **ready**. Otherwise, if
there is no local shell tool, stop here.
Say only “I can’t use the CLI in this chat. Open Claude Code on the computer
with Salesforce CLI and ask [pending question] using the CLI.” Never provide
commands for a disabled or denied shell. Do not claim to have tested access.

With a local shell, ask **Sign in with your browser** or
**Use an existing alias** unless already clear. Stop for that choice. A new
user needs no alias knowledge. For an existing sign-in, ask for just the intended org alias
in Claude. Skip setup and verify it. Never list accounts or use the default.

## Sign in

For a new sign-in in Claude Code, check availability with `sf --version` only,
if the shell is available. If missing, link to the
[Salesforce CLI installer](https://developer.salesforce.com/docs/platform/sfdx-setup/guide/sfdx-setup-install-cli.html).
Let the user install it and reopen their terminal if needed. On **ready**
check availability again. If the host has no shell, stop as above.
Do not install software. Stop on a blocked shell. Never give a workaround.

Ask **Production or sandbox?** if unknown. Propose a fresh alias like
`review-7b34ac19`, with a different eight-character lowercase hex suffix each
time. Aliases are global. Ask for confirmation in one short prompt, e.g.

> **Start sandbox sign-in as [alias]?** Confirm this label is unused.
> Salesforce CLI saves access on this computer. It may have broader rights.
> I’ll only read data and leave your default org unchanged.
> **Start** · **Cancel**

If taken, propose another alias. Never overwrite an existing alias. Before
starting, tell the user to check the org and finish sign-in in their browser.
After explicit approval replace ALIAS with exactly the confirmed fresh label
matching `^review-[a-f0-9]{8}$`. Use only the matching command. In a POSIX shell
suppress both login streams as shown so only exit status is used. No JSON login.

Production

    sf org login web --instance-url https://login.salesforce.com --alias ALIAS >/dev/null 2>&1

Sandbox

    sf org login web --instance-url https://test.salesforce.com --alias ALIAS >/dev/null 2>&1

If a POSIX shell is unavailable, stop before login. Never ask for output.
If login fails or times out, check whether the browser step finished.
Stop on cancellation. If My Domain is required, have the
user sign in through their approved company domain in the browser or select
an existing approved alias. Never accept URLs as shell input.

## Verify and read

After CLI login ask the user to confirm the intended org with **ready** and follow
[verify and resume](onboarding.md#verify-and-resume). For pipeline access use

    sf data query --target-org ALIAS --json --query 'SELECT Id FROM Opportunity WHERE Id = null LIMIT 1'

If the shell is unavailable, say you cannot verify CLI access here. Keep the
question for a session with command access. Never interpret pasted login
output, an alias or an unverified sign-in as access.

Every existing alias must fully match `[A-Za-z][A-Za-z0-9_-]{0,39}`. Reject
other input before use, including flags, usernames, URLs, whitespace or shell
syntax. Ask for just a safe alias. Pass it as a separate `--target-org` argument
on **every** read. Never combine data from multiple connections.

Run one command per call. Pass arguments separately. For shell reads, quote
each argument safely after validation. Never insert raw user or record text
into a command. No pipes, scripts, redirects on reads or extra commands. No
org display, auth list, diagnostic or configuration commands. Outside sign-in
and availability, use only `sf data query` with a read-only `SELECT` or the
fixed report metadata GET below.

See [browser login](https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_org_login_web.html)
and [data queries](https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_data_query.html).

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
