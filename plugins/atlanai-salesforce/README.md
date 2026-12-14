# Sales Analytics Agent

Ask Claude how much pipeline closes this quarter, which renewals are due or how often
your team wins. Each answer explains the dates, fields and filters behind the number.
Atlan builds this independent, read-only integration for Salesforce.

## You need

- **For the sample**, only Claude with the plugin enabled. The fictional data is included.
- **For your own data**, a Salesforce connection in Claude with permission to run SOQL
  read queries against the objects you need. Sign in to the intended org through that
  connection. To set one up, follow [Salesforce's Claude setup guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/claude.html)
  and choose [SObject Reads](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/references/reference/sobject-reads.html).
- **Optional**, an existing signed-in Salesforce CLI (`sf`) in Claude Code, or an Atlan
  Trident connection for shared definitions or Salesforce access. Direct access and
  the sample work without an Atlan account.

## Quick start

[Install Sales Analytics Agent](#install), then ask Claude the following question.
In Claude Code you can run it directly with the skill name.

```text
/sales-analytics-agent:salesforce-ask Using the built-in sample, how much pipeline is open by region?
```

Expect **$150,000** across **3 open opportunities**, with $90,000 in the East and $60,000
in the West. The answer should say it used the sample. No sign-in to Salesforce is needed.

## Samples

Try these prompts against the [fictional opportunity summary](skills/salesforce-ask/references/sample.md)
for calendar Q1 2026. All amounts are in US dollars.

| Ask Claude | Expected result |
|---|---|
| Using the Sales Analytics Agent sample, how many opportunities are open in each region? | East 2, West 1. Total 3. |
| Using the Sales Analytics Agent sample, what share of open pipeline value is in the East? | 60%, or $90,000 of $150,000. |
| Using the Sales Analytics Agent sample, what was our win rate by count among closed opportunities? | 40%, or 2 wins out of 5 closed. The 3 open deals are excluded. |

## How it works

Claude checks the meaning of the measure against accessible Salesforce metadata and,
if you choose it, a released metric in Atlan Trident. It asks Salesforce for aggregates
and checks the breakdown against the total. Only records visible to your sign-in count.

**Based on** names the source, date field, filters and assumptions. **Good to know**
flags material limits, such as missing history or a partial period. Ask to see the SOQL
to inspect a query. A correction to a rule applies to the conversation only.

## Skills

The [salesforce-ask skill](skills/salesforce-ask/SKILL.md) answers questions in plain
language. Once connected, try these prompts with your data.

- How much open Salesforce pipeline closes this fiscal quarter, by owner?
- Which Salesforce renewal opportunities are due next month? List the ten largest by amount.
- What was our Salesforce win rate by count last quarter? Show the numerator and denominator.

## Install

In **Claude or Cowork**, open **Customize → Plugins → Add → Add marketplace**, enter
`atlanai/salesforce-analytics` and install **Sales Analytics Agent**. Access to the
GitHub repository is required while it is private.

In **Claude Code**, run this in a terminal.

```sh
claude plugin install sales-analytics-agent --marketplace atlanai/salesforce-analytics
```

If the marketplace is already available in your session, run
`/plugin install sales-analytics-agent@atlan-salesforce`. Run `/reload-plugins` after
installation. Use the same plugin manager for updates. In a terminal, run
`claude plugin update sales-analytics-agent@atlan-salesforce` and restart Claude Code.

**Upgrading from 0.1 or 0.2?** The plugin ID changed in 0.3.0. Disable the old
`salesforce-analytics` entry, refresh the marketplace and install `sales-analytics-agent`.
Update saved prompts to use `/sales-analytics-agent:salesforce-ask`. Your Salesforce
connection stays the same.

## When it goes wrong

| What you see | What to do |
|---|---|
| Claude cannot find the skill | Check that Sales Analytics Agent is enabled and reload plugins. |
| The connector cannot run a query | Select a Salesforce connection that supports SOQL reads. |
| The org or field is unavailable | Check the signed-in org and read permissions with your admin. |
| A number differs from a report | Ask Claude to compare date fields, currency, stage filters and record visibility with the named report. |
| Last quarter's pipeline is missing | Ask whether a snapshot or tracked history covers that date. Today's records alone cannot reconstruct it. |

## Help

[Report an issue](https://github.com/atlanai/salesforce-analytics/issues) with your plugin
version and a synthetic example. Leave out records, identifiers and credentials.
Report security concerns privately through [Atlan's responsible disclosure program](https://atlan.com/responsible-disclosure-program/).

## Privacy

- **Runs.** The plugin contains instructions and a sample. It adds no server, hooks,
  background jobs, executable helpers, downloads or telemetry. Installation grants
  no Salesforce permissions. For the sample, Claude reads the bundled files only.
- **Reads.** For live questions Claude sends read-only queries to the selected Salesforce
  connection. They may contain requested filters and return aggregates, field and stage
  definitions, relevant report metadata and the limited records needed for a list or
  history question. Results enter the Claude conversation. The skill makes no record changes.
- **Optional routes.** If you choose the Salesforce CLI, Claude can run `sf data query`
  and a report metadata GET with `sf api request rest`. If you choose Trident for
  definitions, Claude sends generic metric terms to Atlan and receives definitions.
  When you select Salesforce through Trident, its gateway processes queries and results.
  Direct Salesforce queries do not pass through Atlan.
- **Credentials.** Use your provider's sign-in. Never put passwords, tokens or
  credentials in chat. The plugin does not collect or save them.
- **Storage and retention.** The plugin keeps no database, query cache, files of results
  or user profiles. Claude, your connected services and any CLI you select apply their
  own logging and retention settings. See [Atlan's privacy policy](https://atlan.com/privacy-policy/),
  [Anthropic's privacy policy](https://www.anthropic.com/legal/privacy) and
  [Salesforce's privacy statement](https://www.salesforce.com/company/legal/privacy/).
- **Stop access.** Disable or uninstall Sales Analytics Agent in the plugin manager.
  Disconnect any separately authorized service in its own settings. Manage conversation
  history with Claude's controls.

## Source

[Source code](https://github.com/atlanai/salesforce-analytics/tree/main/plugins/atlanai-salesforce)
· [Apache 2.0 license](LICENSE) · [Notice](NOTICE)
