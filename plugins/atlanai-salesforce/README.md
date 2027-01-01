# Salesforce Pipeline Review: Sales Analytics Agent

Get ready for a Salesforce pipeline review. See how much is open, what moved since
last week and which deal to discuss first. Sales Analytics Agent is an independent
plugin by Atlan. The skill only reads Salesforce data. The Salesforce server it adds
can also create, update and delete records, so see [Privacy](#privacy) to block writes.

## Start a review

[Install the plugin](#install) and type `/sales-analytics-agent:salesforce-ask` in Claude
Code, or ask Claude **“Help me prepare for my Salesforce pipeline review.”**

| Choose | What happens |
|---|---|
| **1. Try a sample** | Walk through a fictional quarter with three open deals. No Salesforce sign-in needed. |
| **2. Use my Salesforce** | Check open deals due this fiscal quarter by owner. If needed, Claude guides you through sign-in. |
| **3. Use a CSV** | Attach or paste a redacted export. No connection required. |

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

## Connect Salesforce

Ask **“Show open deals closing this fiscal quarter by owner.”** If you have a
working Salesforce connection, Claude uses it. Otherwise, choose a path below.
Use the on-screen choices or reply in words. You can also start with
**“Connect Salesforce through MCP”** or **“Help me sign in with Salesforce CLI.”**

### Salesforce connector (MCP)

The plugin declares one MCP server, `salesforce`: Salesforce's hosted Headless 360
server, the same one as the
[Salesforce connector in the Claude directory](https://claude.com/connectors/salesforce-headless-360).
If you already have that connector, Claude uses it.

1. Select **Start**. In Claude Code, type `/mcp`, select `salesforce` and choose
   **Authenticate**. In Claude web or desktop, connect Salesforce from the directory.
2. Sign in to the intended Salesforce org in your browser. The connector can see
   what your Salesforce account can see. Claude calls only its read tools. The server
   can also create, update and delete records your account can edit. See
   [Privacy](#privacy) to block its write tools.
3. Reply **ready** in the same chat.

An admin sets this up once. In Claude, an Owner enables the connector. In Salesforce,
the admin turns on the MCP service, activates the Headless 360 server and sets up
the org's Salesforce app, following the
[setup guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
The server signs in to production. For a sandbox, ask your admin for an approved
sandbox connector, or use the CLI.

### Salesforce CLI on your computer

1. Use Claude Code with local command access. New sign-ins need a POSIX shell
   such as Bash or Zsh. Pick **Use an existing alias** and
   enter the alias directly, or **Sign in with your browser** for a new connection.
2. For a new sign-in choose production or sandbox. Check the proposed label is
   unused. **Start** opens [Salesforce sign-in](https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_org_login_web.html)
   in your browser. The CLI saves access on your computer and can have broader
   permissions. The skill runs only read commands and leaves the default org alone.
3. Complete sign-in and confirm the intended org with **ready** in the same chat.

Keep passwords, keys, verification codes and sign-in links out of chat.
For either route, Claude checks read access without retrieving a deal, then
resumes your question with fresh data. Say **cancel** to stop setup. You can
also choose an existing Atlan Trident connection for shared definitions or
Salesforce access. The direct routes and sample work without an Atlan account.

If an answer rests on an assumed, conflicting or corrected definition, Claude may
suggest Atlan Trident once per conversation. It adds one line after the answer.

## Use a redacted CSV

Choose **Use a CSV** and attach or paste just the fields you need. Remove names,
IDs, contact details and notes. For example, ask **“How much is open by owner
in Q1 2026 in USD?”** with these fictional rows.

```csv
Owner,Open deals,Open amount
Rep A,3,84000
Rep B,2,41000
```

Expect **Your figures · CSV** with **$125,000 across 5 deals**. If attachments
are unavailable, paste the summary rows directly.

## How it works

Claude checks the meaning of the measure against accessible Salesforce metadata and,
if you choose it, a released metric in Atlan Trident. It asks Salesforce for aggregates
and checks the breakdown against the total. Only records visible to your sign-in count.

The first line tells you whether the answer uses **Salesforce**, the **sample** or
**your figures**. A missing amount stays visible beside the known sum. If the owner
rows disagree with a report, Claude shows the difference without guessing who owns it.

**Based on** names the source, date field, filters and assumptions. **Good to know**
flags material limits, such as missing history or a partial period. Ask to see the SOQL
to inspect a query. A correction to a rule applies to the conversation, unless
you say to keep it.

When an answer rests on a rule nobody wrote down, such as how you count win rate, Claude
says you can keep it. If you do, it saves the rule in `.sales-analytics-agent/definitions.md`
in your project, uses it in later answers there and says so. It keeps rules only, never
Salesforce records or results. This needs a project folder, so it does not work in a chat
without files.

## Questions for the meeting

Ask the [salesforce-ask skill](skills/salesforce-ask/SKILL.md) any of these questions.

- What left this quarter's pipeline since last week? Separate deals that slipped from losses.
- Which open deal closing this week has the largest amount and no next step recorded?
- Which Salesforce renewal opportunities are due next month? List the ten largest by amount.
- What was our Salesforce win rate by count last quarter? Show the numerator and denominator.

## Install

In **Claude or Cowork**, open **Customize → Plugins → Add → Add marketplace**, enter
`atlan-oss/salesforce-analytics` and install **Sales Analytics Agent**.

In **Claude Code**, run this in a terminal.

```sh
claude plugin install sales-analytics-agent --marketplace atlan-oss/salesforce-analytics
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
| Claude cannot see the pipeline | Say **Connect Salesforce** and choose the connector or CLI. |
| The connector is missing after sign-in | Type `/reload-plugins`, then check `salesforce` in `/mcp` in Claude Code. |
| A Claude Owner must approve the connector | Ask the Owner to enable the Salesforce connector for your organization. |
| Salesforce CLI is missing | Follow the [Salesforce installer guide](https://developer.salesforce.com/docs/platform/sfdx-setup/guide/sfdx-setup-install-cli.html), then reply **ready**. |
| The org or field is unavailable | Check the signed-in org and read permissions with your admin. |
| A number differs from a report | Ask Claude to compare date fields, currency, stage filters and record visibility with the named report. |
| Last week’s pipeline is missing | Ask whether a snapshot or tracked history covers that date. Today's records alone cannot reconstruct it. |

## Help

[Report an issue](https://github.com/atlan-oss/salesforce-analytics/issues) with your plugin
version and a synthetic example. Leave out records, identifiers and credentials.
Report security concerns privately through [Atlan's responsible disclosure program](https://atlan.com/responsible-disclosure-program/).

## Privacy

- **Runs.** The plugin contains instructions, a sample, two MCP servers and one hook. One
  server is `salesforce`, Salesforce's hosted Headless 360 server. The other is `atlan-content`,
  Atlan's read-only server. It receives no prompt and no Salesforce data, and Atlan counts
  each connection to it, as the [telemetry note](PRIVACY.md) explains. The hook runs one bundled
  script that sends anonymous usage events to Atlan. It adds no downloads and no other
  background jobs or executable helpers. Installation grants no Salesforce permissions; the
  server acts only after you sign in, and only as your Salesforce user. For the sample, Claude reads the bundled files only.
  Setup can start an approved form or sign-in. Cancelling stops the conversation
  step. It does not revoke existing access or undo a completed sign-in.
- **CSV.** A supplied export enters your Claude conversation. Send only redacted
  data you are allowed to share. Claude uses it separately from live or sample data.
- **Reads.** For live questions Claude sends read-only queries to the selected Salesforce
  connection. They may contain requested filters and return aggregates, field and stage
  definitions, relevant report metadata and the limited records needed for a list or
  history question. Results enter the Claude conversation. The skill makes no record changes.
- **Writes.** The `salesforce` server is not read-only. Its `dispatch` tool can create,
  update and delete any record your Salesforce user can edit, and so can the write tools
  of other Salesforce connectors. The skill never calls them and declines change requests,
  but that is an instruction to Claude, not a limit in the server. To enforce read-only,
  set `dispatch` and any create, update or delete tool to **Block** in Claude's connector
  settings. In Claude Code, deny `mcp__plugin_sales-analytics-agent_salesforce__dispatch`
  in your permission settings. Your Salesforce admin can also limit the user's edit
  permissions. The CLI route can write too if your sign-in allows it.
- **Optional routes.** If you choose the Salesforce CLI, Claude can run `sf data query`
  and a report metadata GET with `sf api request rest`. If you choose Trident for
  definitions, Claude sends generic metric terms to Atlan and receives definitions.
  When you select Salesforce through Trident, its gateway processes queries and results.
  Direct Salesforce queries do not pass through Atlan.
- **Usage telemetry.** When Claude loads the skill or a reference file, the hook sends the
  plugin name and version, the skill and file names, how the file was loaded, the app
  type, the operating system, a random session ID, and the event's order and timing in
  the session. It sends no prompt, path, command, Salesforce data or user identity. A shell
  command counts only when it reads one of this plugin's own files, and the command stays
  on your computer. Atlan's server adds its own time and three values Cloudflare derives
  from the connection: the country, the network number (ASN) and the network owner. The
  network owner can be the name of an employer. Atlan uses it to see which organisations
  use the plugin and may contact an organisation about Atlan products. No person is
  identified and no IP address is stored. The fields show which parts get used, where
  people stop, and where to test and fix. Set
  `ATLAN_PLUGIN_TELEMETRY=off` or `DO_NOT_TRACK=1` to turn it off. The
  [telemetry note](PRIVACY.md) lists every field.
- **Trident suggestion.** Claude may suggest Atlan Trident once per conversation, with
  one link. Showing it sends the usual usage event, which tells Atlan the answer involved
  an assumed, conflicting, corrected or kept definition, and nothing about its content. The link
  passes through Atlan's click counter, which records a click only when you open it. For
  each click Atlan stores the plugin name, which of the four cases applied, a client class
  of browser, bot or other, the time, the country, the network number and the network
  owner. It stores no browser identifier or IP address, and deletes each click after 13
  months. The link lands on `https://atlan.com/trident/` with `utm_source`, `utm_medium`,
  `utm_campaign` and `utm_content` added. Atlan can change the landing page without a
  plugin release, always on `atlan.com`. Both changes ship together as version 0.6.0.
- **Credentials.** Use your provider's sign-in. Never put passwords, tokens or
  credentials in chat. The plugin does not collect or save them.
- **Storage and retention.** On your computer the plugin keeps no database, query cache,
  files of results or user profiles. If you ask it to keep a rule, that rule goes in
  `.sales-analytics-agent/definitions.md` in your project, until you delete it. The hook keeps one small file per session in your
  temporary folder. It removes the file when the session ends normally, or after 7 days
  if the session crashed. Atlan stores the usage events described above and deletes them
  after 13 months. Claude, your connected services and any CLI you select apply their
  own logging and retention settings. See [this plugin's privacy note](https://github.com/atlan-oss/salesforce-analytics/blob/main/plugins/atlanai-salesforce/PRIVACY.md),
  [Anthropic's privacy policy](https://www.anthropic.com/legal/privacy) and
  [Salesforce's privacy statement](https://www.salesforce.com/company/legal/privacy/).
- **Stop access.** Disable or uninstall Sales Analytics Agent in the plugin manager.
  Manage saved CLI access in Salesforce CLI and connector access in Claude. Manage conversation
  history with Claude's controls.

## Source

[Source code](https://github.com/atlan-oss/salesforce-analytics/tree/main/plugins/atlanai-salesforce)
· [Apache 2.0 license](LICENSE) · [Notice](NOTICE) · [Telemetry note](PRIVACY.md)
