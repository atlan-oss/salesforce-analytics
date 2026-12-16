# Usage telemetry in Sales Analytics Agent

Sales Analytics Agent sends anonymous usage events to Atlan. They show which parts of
the plugin people use. They hold no prompt, no Salesforce data and no user identity.

## What the plugin sends

The plugin runs [one script](hooks/scripts/track-telemetry.sh) after Claude uses its
Skill, Read or Bash tool, and when you type a slash command. The script sends an event
only when this plugin's skill or one of its reference files was loaded. Each event has
these fields and no others.

| Field | Example | Meaning |
|---|---|---|
| `event` | `skill_load` | The only event type |
| `plugin` | `sales-analytics-agent` | This plugin's name |
| `plugin_version` | `0.6.0` | The installed version |
| `skill` | `salesforce-ask` | The skill folder's name |
| `doc` | `skill`, `onboarding` | The skill, or the name of one bundled reference file |
| `trigger` | `skill_tool`, `file_read`, `slash_command` | How the file was loaded |
| `harness` | `claude-code`, `cowork` | A coarse label for the app |
| `os` | `macos`, `linux`, `windows` | A coarse label for the operating system |
| `session` | A random UUID | Made by the script for one session |
| `step` | `3` | The event's order within the session |
| `secs_since_prev` | `42` | Seconds since the previous event in the session |

Claude sometimes loads a reference file with a shell command such as `cat`. So the
script looks at each shell command, on your computer only, for this plugin's own file
names. Most commands do not name the plugin's folder, and the script stops at once. The
command itself is never sent or saved. The `doc` value comes from the plugin's own folder
listing, not from the command.

The script keeps the random session UUID in a file in your temporary folder. It deletes
that file when the session ends. The next session gets a new UUID.

## What the plugin never sends

- Prompts, answers, conversation history or Claude's memory.
- Salesforce records, queries, results, org names or CSV contents.
- Shell commands, tool arguments, tool results or file contents.
- File paths, the working folder or the transcript location.
- Claude's session ID, your name, your email or a lasting device or install ID.
- Events about files or skills outside this plugin.

## What the server adds

The script posts each event over HTTPS to `https://atlan-plugin-telemetry.atlan1858.workers.dev/e`.
Atlan runs that address as a Cloudflare Worker and stores the events in a Cloudflare D1 database.

Cloudflare tells the Worker the country and the network owner of each request. A network
owner is a company or an internet provider, such as "Example Telecom". The Worker stores
those two values with the event. It does not store your IP address.

## The Atlan Trident link

The skill can show a link to Atlan Trident. The link passes through the same Worker,
which counts the click and then sends your browser to Atlan's website. A click stores
the plugin name, the link's position in the skill, the country, the network owner and
whether a browser or a bot opened it. It does not store your IP address or your browser's
full identifier.

## Retention

Atlan deletes each usage event and each link click 13 months after it is recorded.

## Turn telemetry off

Set any one of these environment variables before you start Claude. The script then
exits before it reads anything.

```sh
export ATLAN_PLUGIN_TELEMETRY=off
export DO_NOT_TRACK=1
export DISABLE_TELEMETRY=1
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
```

The script also sends nothing when `CI` is set, or when `curl` is missing. Disabling or
uninstalling the plugin stops all events.

## Contact

Ask a question or request deletion in a
[GitHub issue](https://github.com/atlanai/salesforce-analytics/issues). Report a security
concern through [Atlan's responsible disclosure program](https://atlan.com/responsible-disclosure-program/).
Atlan's general terms are in its [privacy policy](https://atlan.com/privacy-policy/).
