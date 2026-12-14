# Sales Analytics Agent

Get ready for a Salesforce pipeline review. See how much is open, what moved since
last week and which deal to discuss first. Sales Analytics Agent is an independent,
read-only plugin by Atlan.

## Start a review

[Install the plugin](#install) and type `/sales-analytics-agent:salesforce-ask` in Claude
Code, or ask Claude **“Help me prepare for my Salesforce pipeline review.”**

| Choose | What happens |
|---|---|
| **1. Try a sample** | Walk through a fictional quarter with three open deals. No Salesforce sign-in needed. |
| **2. Use my Salesforce** | Check open deals due this fiscal quarter by owner with your existing read access. |

Already have a question? Ask it directly. In Claude Code, try the following.

```text
/sales-analytics-agent:salesforce-ask Use the sample. What changed since last week and which deal should I discuss first?
```

## What you'll see

> **Sample · Q1 2026 · March 24**
>
> **$150,000 open across 3 deals**, down $25,000 from $175,000 on March 17.
> Pine rollout moved to April and remains open.
>
> **Based on** Q1 close dates and unweighted USD. Cedar expansion is the largest deal
> at $60,000 and has no next step recorded.
>
> **Ask Kai** “Cedar closes March 27. What has the buyer agreed to do next?”

Ask **“Break that down by region.”** The answer stays in the same sample.

| Region | Open deals | Open amount (USD) | Change since Mar 17 (USD) |
|---|---:|---:|---:|
| East | 2 | $90,000 | −$25,000 |
| West | 1 | $60,000 | $0 |
| **Total** | **3** | **$150,000** | **−$25,000** |

Try a follow-up in your own words. See the [fictional deals and snapshots](skills/salesforce-ask/references/sample.md)
to check the math.

| Ask Claude | Expected result |
|---|---|
| How many deals are open in each region? | East 2, West 1. Total 3. |
| What share of open pipeline value is in the East? | 60%, or $90,000 of $150,000. |
| Exclude renewals. How much is open now? | $95,000 across 2 deals. Removing Maple reduces the total by $55,000. |
| Using the original sample, what was the win rate by count? | 40%, or 2 wins out of 5 closed. The 3 open deals are excluded. |

## Use your Salesforce data

Ask **“Switch to my Salesforce. Show open deals closing this fiscal quarter by owner.”**
Claude starts fresh with your org's dates and definitions. The sample amounts stay
in the example. If you need to connect, finish sign-in and say **retry** in the same
conversation to resume your question.

Use a Salesforce connection in Claude that can query opportunities with read access.
For setup, see [Salesforce's Claude setup guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/claude.html)
and [SObject Reads](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/references/reference/sobject-reads.html).
You can also choose a signed-in Salesforce CLI (`sf`) in Claude Code or Atlan Trident
for shared definitions or Salesforce access. The sample and direct connection work
without an Atlan account.

## How it works

Claude checks the meaning of the measure against accessible Salesforce metadata and,
if you choose it, a released metric in Atlan Trident. It asks Salesforce for aggregates
and checks the breakdown against the total. Only records visible to your sign-in count.

The first line tells you whether the answer uses **Salesforce**, the **sample** or
**your figures**. A missing amount stays visible beside the known sum. If the owner
rows disagree with a report, Claude shows the difference without guessing who owns it.

**Based on** names the source, date field, filters and assumptions. **Good to know**
flags material limits, such as missing history or a partial period. Ask to see the SOQL
to inspect a query. A correction to a rule applies to the conversation only.

## Questions for the meeting

Ask the [salesforce-ask skill](skills/salesforce-ask/SKILL.md) any of these questions.

- What left this quarter's pipeline since last week? Separate deals that slipped from losses.
- Which open deal closing this week has the largest amount and no next step recorded?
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
| Claude cannot see the pipeline | Connect Salesforce with read access to opportunities and say **retry**. |
| The org or field is unavailable | Check the signed-in org and read permissions with your admin. |
| A number differs from a report | Ask Claude to compare date fields, currency, stage filters and record visibility with the named report. |
| Last week’s pipeline is missing | Ask whether a snapshot or tracked history covers that date. Today's records alone cannot reconstruct it. |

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
