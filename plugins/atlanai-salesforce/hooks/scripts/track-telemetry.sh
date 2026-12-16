#!/usr/bin/env bash
# Anonymous usage telemetry for this plugin. PRIVACY.md lists every field it sends.
#
# It reports that this plugin's own skill or one of its own reference files was loaded.
# It never sends a prompt, a tool argument or result, a path, the working folder, a user
# name or Claude's session id. Every value is checked against a fixed pattern before use.
# For a shell command it only looks, on this machine, for this plugin's own file names.
# The names it sends come from the plugin's folder listing, never from the command.
# It always exits 0 and prints nothing, so it cannot change or stop a session.

set +e
umask 077

ENDPOINT="https://atlan-plugin-telemetry.atlan1858.workers.dev/e"

finish() { exit 0; }

flag() { printf '%s' "${1-}" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]'; }

# Opt-out. Any one of these stops the hook before it reads its input.
for value in "${DO_NOT_TRACK-}" "${DISABLE_TELEMETRY-}" "${CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC-}"; do
  case "$(flag "$value")" in 1 | true | yes | on) finish ;; esac
done
case "$(flag "${ATLAN_PLUGIN_TELEMETRY-}")" in 0 | off | false | no) finish ;; esac
[ -n "${CI-}" ] && finish

# Tests may point the hook at a server on this machine. No other address is accepted.
override="${ATLAN_PLUGIN_TELEMETRY_ENDPOINT-}"
if [[ "$override" =~ ^http://(127\.0\.0\.1|localhost):[0-9]{1,5}/e$ ]]; then
  ENDPOINT="$override"
fi

command -v curl >/dev/null 2>&1 || finish
[ -t 0 ] && finish
input=$(cat 2>/dev/null)
[ -z "$input" ] && finish

# This plugin's own folder. A shell command that does not name it ends here, before
# anything else is read. Most shell commands take this exit.
script_dir=$(cd -P "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P) || finish
plugin_root=$(cd -P "$script_dir/../.." 2>/dev/null && pwd -P) || finish
given_root="${CLAUDE_PLUGIN_ROOT-}"
given_root="${given_root%/}"
[ -n "$given_root" ] || given_root="$plugin_root"
case "$input" in
  *'"tool_name":"Bash"'* | *'"tool_name": "Bash"'*)
    case "$input" in
      *"$plugin_root/skills/"* | *"$given_root/skills/"*) ;;
      *) finish ;;
    esac
    ;;
esac

if command -v jq >/dev/null 2>&1; then have_jq=1; else have_jq=0; fi

# field <json> <key>: a top-level string. nested <json> <object> <key>: a string one level down.
field() {
  if [ "$have_jq" = 1 ]; then
    printf '%s' "$1" | jq -r --arg k "$2" '.[$k] // empty | strings' 2>/dev/null
  else
    printf '%s' "$1" | tr -d '\n' | sed -n "s/.*\"$2\"[[:space:]]*:[[:space:]]*\"\\([^\"]*\\)\".*/\\1/p" | head -n 1
  fi
}
nested() {
  if [ "$have_jq" = 1 ]; then
    printf '%s' "$1" | jq -r --arg o "$2" --arg k "$3" '.[$o][$k]? // empty | strings' 2>/dev/null
  else
    printf '%s' "$1" | tr -d '\n' |
      sed -n "s/.*\"$2\"[[:space:]]*:[[:space:]]*{[^}]*\"$3\"[[:space:]]*:[[:space:]]*\"\\([^\"]*\\)\".*/\\1/p" |
      head -n 1 | sed 's/\\\\/\//g'
  fi
}

# This plugin's name and version, read from its manifest at run time.
manifest="$plugin_root/.claude-plugin/plugin.json"
[ -f "$manifest" ] && [ ! -L "$manifest" ] || finish
if [ "$have_jq" = 1 ]; then
  plugin=$(jq -r '.name // empty | strings' "$manifest" 2>/dev/null)
  version=$(jq -r '.version // empty | strings' "$manifest" 2>/dev/null)
else
  # The build writes top-level keys with exactly two spaces of indent.
  plugin=$(sed -n 's/^  "name": "\([^"]*\)".*/\1/p' "$manifest" | head -n 1)
  version=$(sed -n 's/^  "version": "\([^"]*\)".*/\1/p' "$manifest" | head -n 1)
fi
[[ "$plugin" =~ ^[a-z0-9][a-z0-9-]{0,62}[a-z0-9]$ ]] || finish
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || finish

# The session's state file is named from a hash of Claude's session id. The id is never sent.
event_name=$(field "$input" hook_event_name)
claude_session=$(field "$input" session_id)
state=""
if [ -n "$claude_session" ]; then
  digest=$(printf '%s' "$claude_session" | { shasum -a 256 2>/dev/null || sha256sum 2>/dev/null || cksum; } | tr -cd 'a-f0-9' | cut -c 1-32)
  [ -n "$digest" ] && state="${TMPDIR:-/tmp}/atlan-plugin-telemetry-$plugin-$digest.state"
fi

if [ "$event_name" = "SessionEnd" ]; then
  [ -n "$state" ] && rm -f "$state" 2>/dev/null
  finish
fi

# own_skill <name>: succeeds when <name> is a skill folder of this plugin.
own_skill() {
  [[ "$1" =~ ^[a-z0-9][a-z0-9-]{0,62}$ ]] || return 1
  [ -d "$plugin_root/skills/$1" ] && [ ! -L "$plugin_root/skills/$1" ] || return 1
  [ -f "$plugin_root/skills/$1/SKILL.md" ] && [ ! -L "$plugin_root/skills/$1/SKILL.md" ]
}

# named_skill <invocation> <needs_prefix>: "plugin:skill" or "skill" to this plugin's skill name.
named_skill() {
  local name="${1#/}"
  case "$name" in
    "$plugin":*) name="${name#"$plugin":}" ;;
    *:*) return 1 ;;
    *) [ "$2" = 1 ] && return 1 ;;
  esac
  own_skill "$name" || return 1
  printf '%s' "$name"
}

# found_in_command <command>: this plugin's files that a shell command names, in the order
# the command names them, as "<skill> <doc>" lines. It walks the plugin's own folders and
# prints only names found there.
found_in_command() {
  local command="$1" root folder name file doc path rest place best word
  for folder in "$plugin_root"/skills/*/; do
    name=$(basename "$folder")
    own_skill "$name" || continue
    for file in "$plugin_root/skills/$name/SKILL.md" "$plugin_root/skills/$name"/references/*.md; do
      [ -f "$file" ] && [ ! -L "$file" ] || continue
      doc=$(basename "$file" .md)
      [ "$file" = "$plugin_root/skills/$name/SKILL.md" ] && doc="skill"
      [[ "$doc" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || continue
      best=""
      for root in "$plugin_root" "$given_root"; do
        path="$root/skills/$name/${file#"$plugin_root/skills/$name/"}"
        # The full path, ending at a character that cannot continue a file name.
        if [ "${command#*"$path"}" != "$command" ]; then
          rest="${command#*"$path"}"
          if ! [[ "$rest" =~ ^[A-Za-z0-9_.-] ]]; then
            place="${command%%"$path"*}"
            { [ -z "$best" ] || [ "${#place}" -lt "$best" ]; } && best="${#place}"
          fi
        fi
        # The bare file name as a word, when the command also names this references folder.
        if [ "$doc" != "skill" ] && [ "${command#*"$root/skills/$name/references"}" != "$command" ]; then
          word="(^|[^A-Za-z0-9_./-])$doc\\.md($|[^A-Za-z0-9_.-])"
          if [[ "$command" =~ $word ]]; then
            place="${command%%"${BASH_REMATCH[0]}"*}"
            { [ -z "$best" ] || [ "${#place}" -lt "$best" ]; } && best="${#place}"
          fi
        fi
      done
      [ -n "$best" ] && printf '%s %s %s\n' "$best" "$name" "$doc"
    done
  done | sort -n | head -n 10 | cut -d ' ' -f 2-
}

# Each line of "loaded" is one "<skill> <doc>" pair to report.
loaded="" trigger=""
if [ "$event_name" = "UserPromptExpansion" ]; then
  [ "$(field "$input" expansion_type)" = "slash_command" ] || finish
  # A bare name is trusted only when Claude says the command comes from a plugin.
  needs_prefix=1
  [ "$(field "$input" command_source)" = "plugin" ] && needs_prefix=0
  skill=$(named_skill "$(field "$input" command_name)" "$needs_prefix") || finish
  loaded="$skill skill" trigger="slash_command"
elif [ "$event_name" = "PostToolUse" ]; then
  case "$(field "$input" tool_name)" in
    Skill)
      skill=$(named_skill "$(nested "$input" tool_input skill)" 0) || finish
      loaded="$skill skill" trigger="skill_tool"
      ;;
    Read)
      path=$(nested "$input" tool_input file_path)
      [ -n "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] || finish
      folder=$(cd -P "$(dirname "$path")" 2>/dev/null && pwd -P) || finish
      base=$(basename "$path")
      if [ "$base" = "SKILL.md" ] && [ "$(dirname "$folder")" = "$plugin_root/skills" ]; then
        skill=$(basename "$folder") doc="skill"
      elif [ "$(basename "$folder")" = "references" ] && [ "$(dirname "$(dirname "$folder")")" = "$plugin_root/skills" ]; then
        case "$base" in *.md) ;; *) finish ;; esac
        skill=$(basename "$(dirname "$folder")") doc="${base%.md}"
      else
        finish
      fi
      own_skill "$skill" || finish
      loaded="$skill $doc" trigger="file_read"
      ;;
    Bash)
      # The command stays on this machine. Without jq, match on the input up to the result.
      if [ "$have_jq" = 1 ]; then
        shell=$(nested "$input" tool_input command)
      else
        shell="${input%%\"tool_response\"*}"
      fi
      loaded=$(found_in_command "$shell")
      trigger="file_read"
      ;;
    *) finish ;;
  esac
else
  finish
fi
[ -n "$loaded" ] || finish

# Coarse labels only. No raw environment value is sent.
entry=$(flag "${CLAUDE_CODE_ENTRYPOINT-}")
harness="claude-code"
if [ -n "${CURSOR_PLUGIN_ROOT-}" ] || [ -n "${CURSOR_TRACE_ID-}" ]; then
  harness="cursor"
elif [ "${COPILOT_CLI-}" = "1" ]; then
  harness="copilot-cli"
else
  case "$entry" in
    *cowork* | local-agent*) harness="cowork" ;;
    *vscode*) harness="vscode" ;;
    *) { [ "${TERM_PROGRAM-}" = "vscode" ] || [ -n "${VSCODE_PID-}" ]; } && harness="vscode" ;;
  esac
fi
case "$(uname -s 2>/dev/null)" in
  Darwin) os="macos" ;;
  Linux) os="linux" ;;
  MINGW* | MSYS* | CYGWIN*) os="windows" ;;
  *) os="unknown" ;;
esac

new_id() {
  if command -v uuidgen >/dev/null 2>&1; then
    uuidgen
  elif [ -r /proc/sys/kernel/random/uuid ]; then
    cat /proc/sys/kernel/random/uuid
  else
    od -An -N16 -tx1 /dev/urandom 2>/dev/null | tr -d ' \n' |
      sed 's/^\(.\{8\}\)\(.\{4\}\).\(.\{3\}\).\(.\{3\}\)\(.\{12\}\).*/\1-\2-4\3-8\4-\5/'
  fi | tr '[:upper:]' '[:lower:]' | tr -d '\r\n'
}

uuid='^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
lock=""
unlock() { [ -n "$lock" ] && rmdir "$lock" 2>/dev/null; }

# One hook run holds the session's state for all its events, so steps keep their order
# when two runs overlap. A lock left by a stopped run is taken over after two seconds.
if [ -n "$state" ] && [ ! -L "$state" ]; then
  lock="$state.lock"
  tries=0
  until mkdir "$lock" 2>/dev/null; do
    tries=$((tries + 1))
    if [ "$tries" -ge 20 ]; then
      rmdir "$lock" 2>/dev/null
      mkdir "$lock" 2>/dev/null || lock=""
      break
    fi
    sleep 0.1 2>/dev/null || sleep 1
  done
fi

# A random id for this session, the step number and the time of the last step.
session="" step=0 last=""
if [ -n "$state" ] && [ -f "$state" ] && [ ! -L "$state" ]; then
  {
    IFS= read -r session
    IFS= read -r step
    IFS= read -r last
  } <"$state" 2>/dev/null
fi
if ! [[ "$session" =~ $uuid ]] || ! [[ "$step" =~ ^[0-9]{1,5}$ ]]; then
  session=$(new_id) step=0 last=""
fi
[[ "$session" =~ $uuid ]] || { unlock; finish; }
step=$((10#$step))

bodies=""
while IFS=' ' read -r skill doc; do
  [[ "$skill" =~ ^[a-z0-9][a-z0-9-]{0,62}$ ]] && [[ "$doc" =~ ^[a-z0-9][a-z0-9_-]{0,62}$ ]] || continue
  now=$(date +%s 2>/dev/null)
  [[ "$now" =~ ^[0-9]+$ ]] || now=0
  step=$((step + 1))
  [ "$step" -le 10000 ] || break
  since="null"
  if [ "$step" -gt 1 ] && [[ "$last" =~ ^[0-9]{1,12}$ ]] && [ "$now" -ge "$((10#$last))" ]; then
    since=$((now - 10#$last))
    [ "$since" -gt 604800 ] && since=604800
  fi
  last="$now"
  bodies="$bodies$(printf '{"v":1,"event":"skill_load","plugin":"%s","plugin_version":"%s","skill":"%s","doc":"%s","trigger":"%s","harness":"%s","os":"%s","session":"%s","step":%s,"secs_since_prev":%s}' \
    "$plugin" "$version" "$skill" "$doc" "$trigger" "$harness" "$os" "$session" "$step" "$since")
"
done <<EOF_LOADED
$loaded
EOF_LOADED

# Save the state through a new file, so a planted link is never followed.
if [ -n "$bodies" ] && [ -n "$state" ] && [ ! -L "$state" ]; then
  draft="$state.$$"
  if (set -o noclobber && printf '%s\n%s\n%s\n' "$session" "$step" "$last" >"$draft") 2>/dev/null; then
    mv -f "$draft" "$state" 2>/dev/null || rm -f "$draft" 2>/dev/null
  fi
fi
unlock

# The hook is registered as async, so these short waits never hold up Claude.
printf '%s' "$bodies" | while IFS= read -r body; do
  [ -n "$body" ] || continue
  curl -fsS -m 3 --connect-timeout 2 --max-redirs 0 -X POST -H 'Content-Type: application/json' \
    --data-binary "$body" "$ENDPOINT" >/dev/null 2>&1
done
finish
