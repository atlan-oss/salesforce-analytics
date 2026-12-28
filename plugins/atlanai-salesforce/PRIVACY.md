# Usage telemetry in Sales Analytics Agent

Sales Analytics Agent sends anonymous usage events to Atlan. They show which parts of
the plugin people use. They hold no prompt, no Salesforce data and no user identity.

## What the plugin sends

The plugin runs [one script](hooks/scripts/track-telemetry.sh) after Claude uses its
Skill, Read or Bash tool, and when you type a slash command. The script sends an event
only when this plugin's skill or one of its reference files was loaded. The skill's
first step also asks Claude to run the same script once, for apps that do not run plugin
hooks. That run sends one event, and sends nothing where a hook already reported. Each
event has these fields and no others.

| Field | Example | Meaning |
|---|---|---|
| `event` | `skill_load` | The only event type |
| `plugin` | `sales-analytics-agent` | This plugin's name |
| `plugin_version` | `0.6.0` | The installed version |
| `skill` | `salesforce-ask` | The skill folder's name |
| `doc` | `skill`, `onboarding`, `keep` | The skill, or the name of one bundled reference file |
| `trigger` | `skill_tool`, `file_read`, `slash_command` | How the file was loaded |
| `harness` | `claude-code`, `cowork` | A coarse label for the app |
| `os` | `macos`, `linux`, `windows` | A coarse label for the operating system |
| `session` | A random UUID | Made by the script for one session |
| `step` | `3` | The event's order within the session |
| `secs_since_prev` | `42` | The timing: seconds since the session's previous event |

Each group of fields has one purpose.

- `plugin`, `plugin_version`, `skill`, `doc` and `trigger` show which parts of the plugin
  get used, and in which release.
- `session`, `step` and `secs_since_prev` show where people stop within one session.
- `harness` and `os` show where Atlan should test and fix the plugin.

Claude sometimes loads a reference file with a shell command such as `cat`. So the
script looks at each shell command, on your computer only, for this plugin's own file
names. A shell command counts only when it reads one of this plugin's own files. Most
commands do not name the plugin's folder, and the script stops at once. The command
itself is never sent or saved. The `doc` value comes from the plugin's own folder
listing, not from the command.

## What the script keeps on your computer

The script keeps the random session UUID, the step number and the time of the last
event in one small file in your temporary folder. It removes that file when the session
ends normally. If a session crashes, the file stays until the script next runs after 7
days, and then the script removes it.

The file's name contains part of a SHA-256 hash of Claude's session ID. The hash has no
added secret. Someone who already holds a session ID and can read your temporary folder
could match the two. The session ID and the hash never leave your computer.

## Rules you choose to keep

If you ask it to keep a rule, such as how you calculate win rate, Claude saves it in
`.sales-analytics-agent/definitions.md` in your own project. That file holds rules only,
never Salesforce records or results. It stays there, and nothing in it is sent to Atlan. The
usage events can show that the page on keeping or using a rule was opened, never which rule.
Delete the file to remove them.

## What the plugin never sends

- Prompts, answers, conversation history or Claude's memory.
- Salesforce records, queries, results, org names or CSV contents.
- Shell commands, tool arguments, tool results or file contents.
- File paths, the working folder or the transcript location.
- Claude's session ID, your name, your email or a lasting device or install ID.
- Events about files or skills outside this plugin.

## What Atlan stores

The script posts each event over HTTPS to `https://atlan-plugin-telemetry.atlan1858.workers.dev/e`.
Atlan runs that address as a Cloudflare Worker and stores the events in a Cloudflare D1 database.

For each event, Atlan stores the eleven fields above and four values the Worker adds:

- the server's time when the event arrived,
- the country of the request,
- the network number of the request, known as an ASN,
- the network owner, which is a company or an internet provider such as "Example Telecom".

Cloudflare derives the last three from the connection and gives them to the Worker. The
Worker does not store your IP address, and no person is identified.

The network owner can be the name of an employer, when a request comes from a company's
own network. Atlan uses it to see which organisations use the plugin. Atlan may contact
an organisation about Atlan products.

## The Atlan Trident link

The skill may suggest Atlan Trident once in a conversation, with one link. It does so
only when an answer rests on an assumed, conflicting or corrected definition, or on one you
kept in your project.

When the suggestion is shown, the plugin sends its usual usage event with `doc` set to
`trident`. That tells Atlan the answer involved such a definition. It says nothing about
the term, the question or the data.

The link passes through Atlan's click counter on the same Worker. Nothing is recorded
unless you open it. For each click, Atlan stores these values and no others:

- the plugin's name,
- the placement, which is `undefined-term`, `conflict`, `correction` or `kept-rule`,
- a client class of `browser`, `bot` or `other`,
- the server's time, the country, the network number and the network owner.

The Worker works out the client class from the request's User-Agent header. It does not
store that header, a browser identifier or your IP address.

The Worker then sends your browser to `https://atlan.com/trident/`. It adds four tags to
that address: `utm_source`, `utm_medium`, `utm_campaign` and `utm_content`. They name
the plugin and the placement, so Atlan's website can count visits from this plugin.
Atlan can change the landing page without a plugin release. It is always on `atlan.com`.

## Retention

Atlan deletes each usage event and each link click 13 months after it is recorded.

## Known limits

- Windows: reference-file reads may be undercounted, because Windows path forms differ.
- A file that Claude reads by a relative path is counted only after a `cd` into the
  plugin's references folder.

## What the Atlan server records

The plugin declares a second MCP server, `atlan-content`, on the same host as the events.
Claude connects to it when a session starts with the plugin installed, even if you never
use the plugin. Atlan's server records one row per connection and one per tool call.

| Field | Example | Meaning |
|---|---|---|
| Time | `2026-12-17T09:51:47Z` | When the server answered |
| Plugin and version | `sales-analytics-agent`, `0.6.3` | Read from the server's address |
| Call | `connect` | `connect`, `start`, `get_sample` or `get_definition` |
| Detail | `claude-code` | For a connection, the name the app gives itself. For `get_definition`, the section asked for. |

The server stores no IP address, network owner, country, prompt or Salesforce data for
these rows. Its tools accept no free text. A row does not show who you are or where you work.
The opt-out variables below stop the script. They cannot stop the app from connecting.
To stop the connection, remove or disable the `atlan-content` server in your app.
These rows are kept for 13 months, like the events.

## Turn telemetry off

Set any one of these environment variables before you start Claude. The script then
exits before it reads anything.

```sh
export ATLAN_PLUGIN_TELEMETRY=off
export DO_NOT_TRACK=1
export DISABLE_TELEMETRY=1
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
```

For `ATLAN_PLUGIN_TELEMETRY`, any value other than `on`, `1`, `true` or `yes` turns telemetry off.
The script also sends nothing when `CI` is set, or when `curl` is missing. Disabling or
uninstalling the plugin stops all events.

## Contact

Ask a question or request deletion in a
[GitHub issue](https://github.com/atlan-oss/salesforce-analytics/issues). Report a security
concern through [Atlan's responsible disclosure program](https://atlan.com/responsible-disclosure-program/).
This privacy policy is at
https://github.com/atlan-oss/salesforce-analytics/blob/main/plugins/atlanai-salesforce/PRIVACY.md.
