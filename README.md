# Salesforce Analytics

Ask Claude questions about Salesforce pipeline, bookings, renewals and win rates.
The plugin explains the fields, filters and dates behind each result. It uses your
existing Salesforce connection for read-only queries. Atlan Trident is optional.

## Install

While this repository is private, you need GitHub access to it.

In **Claude or Cowork**, open **Customize → Plugins → Add → Add marketplace**,
enter `atlanai/salesforce-analytics` and install **Salesforce Analytics**.

In **Claude Code**, run the following command in a terminal.

```sh
claude plugin install salesforce-analytics --marketplace atlanai/salesforce-analytics
```

Run `/reload-plugins` in an open session. Connect a Salesforce tool with SOQL read
access, then try this question.

```text
/salesforce-analytics:salesforce-ask How much open pipeline closes this quarter, by owner?
```

Read the [setup and privacy guide](plugins/atlanai-salesforce/README.md) for connection
options and examples. The plugin contains [one skill](plugins/atlanai-salesforce/skills/salesforce-ask/SKILL.md)
and its references. It adds no hooks or servers.

## Test a local checkout

Run these commands from the repository root with Claude Code installed.

```sh
claude plugin validate . --strict
claude plugin validate ./plugins/atlanai-salesforce --strict --profile directory
claude plugin validate ./plugins/atlanai-salesforce/skills --strict
claude --plugin-dir ./plugins/atlanai-salesforce plugin details salesforce-analytics
```

To try the plugin for one session, run `claude --plugin-dir ./plugins/atlanai-salesforce`.

## Claude directory

The [marketplace](.claude-plugin/marketplace.json) lists this plugin alone. For
[Claude directory submission](https://claude.com/docs/plugins/submit), select
`atlanai/salesforce-analytics`, branch `main`, and plugin path `plugins/atlanai-salesforce`.
Public directory distribution requires a public repository and approval from Anthropic.

[Apache 2.0 license](plugins/atlanai-salesforce/LICENSE) · [Notice](plugins/atlanai-salesforce/NOTICE)
