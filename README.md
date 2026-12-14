# Sales Analytics Agent

Prepare for a Salesforce pipeline review with Claude. See what is open, what moved
since last week and one question to ask a rep. Atlan's read-only plugin works with
Salesforce, a redacted CSV or an included fictional quarter.

## Install

In Claude or Cowork, open **Customize → Plugins → Add → Add marketplace**. Enter
`atlanai/salesforce-analytics` and install **Sales Analytics Agent**. While the repository
is private, you need GitHub access.

In Claude Code, run the following command in a terminal.

```sh
claude plugin install sales-analytics-agent --marketplace atlanai/salesforce-analytics
```

Run `/reload-plugins` in an open session. Start with a question.

```text
/sales-analytics-agent:salesforce-ask Show open pipeline this fiscal quarter by owner.
```

If Salesforce is disconnected, choose **Salesforce connector (MCP)** to start
the connector form or **Salesforce CLI** to sign in on your computer. Claude
fills in the setup details after you approve. Confirm the org in your browser
and return to the same chat. Claude checks access and resumes your question.
See [setup and permissions](plugins/atlanai-salesforce/README.md#connect-salesforce).

You can also choose **Use a CSV** or try the sample without a Salesforce account.

```text
/sales-analytics-agent:salesforce-ask Use the sample. What changed since last week and which deal should I discuss first?
```

Expect **$150,000 across 3 open deals**, down $25,000 because one moved into April.
Try **“Break that down by owner”** or **“Exclude renewals”**. For a guided start, run
`/sales-analytics-agent:salesforce-ask` without a question.

The [plugin guide](plugins/atlanai-salesforce/README.md)
covers connecting an org, live queries, sample answers, updates, troubleshooting and privacy.
Installation adds no servers or hooks.

## Develop and test

The [marketplace](.claude-plugin/marketplace.json) lists one self-contained plugin at
[`plugins/atlanai-salesforce`](plugins/atlanai-salesforce). Edit instructions in
[`salesforce-ask`](plugins/atlanai-salesforce/skills/salesforce-ask). Change metadata and
bump the release version in [plugin.toml](plugin.toml). Run `make build` to regenerate
the marketplace, plugin manifest and skill card together.

With Git and Python 3.11 or later, run `make check` for drift, packaging limits, links
and regression tests. Override the interpreter with `make PYTHON=python3.11 check` if needed.
With Claude Code installed, run `make validate` to also check the marketplace, directory
profile, skills and local discovery. To try one session from a checkout, run
`claude --plugin-dir ./plugins/atlanai-salesforce`.

Optional `make eval` runs [synthetic cases](evals/salesforce/cases) with and without
the plugin. It uses billable Claude calls and keeps the report local under `dist/`.
Cases are staged outside the published plugin. No live Salesforce service is required.

## Release

Validate the plugin folder against the [Claude submission checklist](https://claude.com/docs/plugins/pre-submission-checklist).
Test the sample in a clean profile and confirm live behavior in a test org with synthetic
data. The repository marketplace and the [Claude directory](https://claude.com/docs/plugins/submit)
have separate publishing steps.

[Report a security concern](SECURITY.md) · [Apache 2.0 license](plugins/atlanai-salesforce/LICENSE)
· [Notice](plugins/atlanai-salesforce/NOTICE)
