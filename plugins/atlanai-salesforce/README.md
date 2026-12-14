# Salesforce Analytics

Ask Claude about pipeline, bookings, renewals, win rates and sales activity in Salesforce.
Claude checks your organization's fields and stages, runs read-only queries, and explains
which filters and dates produced the answer. You can ask to see the SOQL behind a number.

Atlan builds this plugin. It works with an existing Salesforce connection and requires
no Atlan account.

## Install

In **Claude or Cowork**, open **Customize → Plugins → Add → Add marketplace**.
Enter `atlanai/salesforce-analytics`, then select **Salesforce Analytics** and click **Install**.

For **Claude Code**, run this command in a terminal.

```sh
claude plugin install salesforce-analytics --marketplace atlanai/salesforce-analytics
```

In an open session, run `/reload-plugins`. If you already have this marketplace,
you can use `/plugin install salesforce-analytics@atlan-salesforce`.

To try a local copy for one session, run `claude --plugin-dir ./plugins/atlanai-salesforce`
from the repository root. You can also pass the path to the plugin ZIP.

## Ask your first question

Connect a Salesforce tool that can run SOQL queries in Claude and sign in to the org
you want to query. Read access is enough. Installing the plugin does not connect an org
or grant new permissions.

If you need a connection, follow [Salesforce's setup guide for Claude](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/claude.html)
and choose [SObject Reads](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/sobject-reads.html)
for read-only access. Then ask Claude a question like this one.

> How much open Salesforce pipeline closes this quarter, by owner?

In Claude Code, you can also call the skill directly.

```text
/salesforce-analytics:salesforce-ask Which renewals are due this quarter, by stage?
```

Check **Based on** for the amount field, close date and rules for including an opportunity.
If your team uses a different definition, tell Claude which one to use in this conversation.
**Good to know** flags limits such as missing history or an incomplete period.

## Access and privacy

- The skill requests only reads. It can inspect Salesforce records, field definitions,
  stages, report filters and formulas. Results are visible in your Claude session and
  reflect the permissions of the Salesforce account you use.
- In Claude Code, you can choose an existing signed-in Salesforce CLI (`sf`) for queries
  and report metadata. The plugin ships no executable code, hooks, MCP server or telemetry.
- If you choose Atlan Trident for shared definitions, Claude searches it with metric
  terms. If you choose a Salesforce connection through Atlan Trident, its gateway also
  handles the queries and results. Direct Salesforce access works independently.

If Claude cannot query Salesforce, check that your connector supports SOQL and has read
access to the required objects. You can also ask about a redacted report export instead.
Never paste a password or token into chat.

[Report an issue](https://github.com/atlanai/salesforce-analytics/issues) ·
[Privacy notice](https://atlan.com/privacy-policy/) · [Apache 2.0 license](LICENSE)
