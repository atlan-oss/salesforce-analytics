# Sales Analytics Agent

Ask Claude about Salesforce pipeline, bookings, renewals and win rates. See the measure,
dates and filters behind each answer. This independent plugin by Atlan works with an
existing Salesforce connection or an included fictional sample.

## Install

In Claude or Cowork, open **Customize → Plugins → Add → Add marketplace**. Enter
`atlanai/salesforce-analytics` and install **Sales Analytics Agent**. While the repository
is private, you need GitHub access.

In Claude Code, run the following command in a terminal.

```sh
claude plugin install sales-analytics-agent --marketplace atlanai/salesforce-analytics
```

Run `/reload-plugins` in an open session. Try the sample without a Salesforce account.

```text
/sales-analytics-agent:salesforce-ask Using the built-in sample, how much pipeline is open by region?
```

Expect 3 open opportunities worth $150,000 in total. The [plugin guide](plugins/atlanai-salesforce/README.md)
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

Optional `make eval` runs [four synthetic cases](evals/salesforce/cases) with and without
the plugin. It uses billable Claude calls and keeps the report local under `dist/`.
Cases are staged outside the published plugin. No live Salesforce service is required.

## Release

Validate the plugin folder against the [Claude submission checklist](https://claude.com/docs/plugins/pre-submission-checklist).
Test the sample in a clean profile and confirm live behavior in a test org with synthetic
data. The repository marketplace and the [Claude directory](https://claude.com/docs/plugins/submit)
have separate publishing steps.

[Report a security concern](SECURITY.md) · [Apache 2.0 license](plugins/atlanai-salesforce/LICENSE)
· [Notice](plugins/atlanai-salesforce/NOTICE)
