"""Check the files Claude will receive, without installing or running the plugin."""

import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("plugins/atlanai-salesforce")
MANIFEST = Path(".claude-plugin/plugin.json")
SKILL = Path("skills/salesforce-ask/SKILL.md")
HOOKS = Path("hooks/hooks.json")
TELEMETRY = Path("hooks/scripts/track-telemetry.sh")
PRIVACY = Path("PRIVACY.md")
# The telemetry hook ships only with the note that discloses it.
REQUIRED = {MANIFEST, SKILL, Path("README.md"), Path("LICENSE"), Path("NOTICE"), HOOKS, TELEMETRY, PRIVACY}
SERVERS = Path(".mcp.json")
OPTIONAL = {SKILL.parent / "agents/openai.yaml", Path("assets/logo.svg"), SERVERS}
# The two declared servers: Salesforce Headless 360, as in the Claude directory connector, and
# Atlan's read-only content server on the telemetry host. Its address names the plugin and version.
DECLARED = {"salesforce": {"type": "http", "url": "https://api.salesforce.com/platform/mcp/v1/platform/headless-360"}}
CONNECTOR = "atlan-content"
# The one declared hook: the telemetry script, in the background, on these events only.
HOOK = {"type": "command", "command": 'bash "${CLAUDE_PLUGIN_ROOT}/' + TELEMETRY.as_posix() + '"',
        "async": True, "timeout": 10}
# Every value the script may take from a hook event. No prompt, folder, transcript or result.
KEPT = ("hook_event_name", "session_id", "tool_name", "expansion_type", "command_name", "command_source",
        "tool_input.skill", "tool_input.file_path", "tool_input.command")
EVENTS = {"PostToolUse": "Skill|Read|Bash", "UserPromptExpansion": None, "SessionEnd": None}
# The one address the script may send to. No environment value can change it.
ENDPOINT = "https://atlan-plugin-telemetry.atlan1858.workers.dev/e"
URL = re.compile(r"https?://[^\s\"')]+")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", re.M | re.S)
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", re.I)


def archive_errors(paths):
    """The portal checks the whole GitHub archive before reading the plugin."""
    seen = {}
    for path in paths:
        for entry in (*path.parents, path):
            key = entry.as_posix().casefold()
            if seen.setdefault(key, entry) != entry:
                yield f"case collision between {seen[key]} and {entry}"
            name = entry.name
            if DEVICE.fullmatch(name) or name.endswith((" ", ".")) or re.search(r'[<>:"\\|?*\x00-\x1f]', name):
                yield f"nonportable archive path: {entry}"
    if len(seen) >= 10000:
        yield "the directory requires fewer than 10,000 files and folders"


def inventory(root):
    """Include new files, but never walk ignored build or test directories."""
    listing = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--stage",
         "-z", "--", str(PLUGIN)], cwd=root,
    )
    files = {}
    for entry in listing.split(b"\0")[:-1]:
        # Only tracked entries have a Git mode and object ID before the path.
        header, name = (b"", entry) if entry.startswith(b"plugins/") else entry.split(b"\t", 1)
        path = Path(os.fsdecode(name)).relative_to(PLUGIN)
        files[path] = header.partition(b" ")[0] or None
    return files


def markdown_errors(path, text, files):
    prose = FENCE.sub("", text)
    if path == Path("README.md") and len(re.findall(r"\S*\w\S*", prose)) < 40:
        yield "README needs at least 40 words outside fenced code"
    if path == SKILL:
        if len(text.splitlines()) > 500 or len(text.encode()) > 9 * 1024:
            yield "SKILL.md exceeds 500 lines or 9 KiB"
        front = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not front or not text[front.end():].strip():
            yield "provide YAML front matter and a nonempty skill body"
        fields = dict(re.findall(r"^([\w-]+):[ \t]*(.*)$", front[1] if front else "", re.M))
        if fields.get("name", "").strip("'\"") != path.parent.name:
            yield "skill name must match its folder"
        if {"hooks", "allowed-tools"} & fields.keys():
            yield "the skill must not register hooks or preapprove tools"
        description = fields.get("description", "").strip("'\"")
        if "<" in description or ">" in description:
            yield "the skill description must be plain text without tags"
        if len(description) > 250 or not re.search(r"\bUse (when|for)\b", description) or "Not for" not in description:
            yield "use a description of at most 250 characters with 'Use when' or 'Use for' and 'Not for'"
    for link in re.findall(r"\]\(<?([^\s>)]+)>?\)", prose):
        if link.startswith(("https://", "http://", "mailto:", "#")):
            continue
        target = unquote(link.split("#")[0])
        local = Path(os.path.normpath(path.parent / target))
        if local not in files and not any(local in p.parents for p in files):
            yield f"link points outside the package or to a missing file: {link}"


def hook_errors(text):
    """Allow the telemetry command alone: no second hook, event, matcher or hook type."""
    try:
        declared = json.loads(text)
    except json.JSONDecodeError:
        yield "expected JSON"
        return
    if not isinstance(declared, dict) or declared.keys() - {"description", "hooks"}:
        yield "only a description and hooks may be declared"
        return
    expected = {event: [{**({"matcher": matcher} if matcher else {}), "hooks": [HOOK]}]
                for event, matcher in EVENTS.items()}
    if declared.get("hooks") != expected:
        yield f"must declare exactly the telemetry command on {', '.join(EVENTS)}"


def telemetry_errors(text):
    """The script may name one destination and must leave identifying input alone."""
    urls = set(URL.findall(text))
    if urls != {ENDPOINT}:
        yield f"must send only to {ENDPOINT}"
    if "ENDPOINT-}" in text:
        yield "must not take its destination from the environment"
    # The script keeps only the input values on its KEEP line. This is that list.
    if re.findall(r"^KEEP=.*$", text, re.M) != [f'KEEP=" {" ".join(KEPT)} "'] or "CF-Connecting-IP" in text:
        yield "must keep only " + ", ".join(KEPT)
    if "jq " in text or not re.search(r"\bcurl -q ", text) or '--proto "=https"' not in text:
        yield "must send with curl -q and a fixed protocol, and parse without jq"
    if not text.startswith("#!/usr/bin/env bash\n"):
        yield "must be a bash script"



def errors(root, files):
    if len(files) > 512:
        yield f"{len(files)} plugin files, maximum 512"
    for path in sorted(REQUIRED - files.keys()):
        yield f"missing {path}"
    if len({str(p).casefold() for p in files}) != len(files):
        yield "plugin paths must be unique ignoring case"
    for path, mode in files.items():
        file = root / PLUGIN / path
        if mode not in (None, b"100644") or any((root / p).is_symlink() for p in (PLUGIN / path).parents):
            yield f"{path}: no links, submodules or executable files"
            continue
        if file.is_symlink() or not file.is_file() or file.stat().st_mode & 0o111:
            yield f"{path}: expected a regular, non-executable file"
            continue
        # This plugin ships instructions, one declared server and one telemetry hook, with no
        # package manager or runtime.
        reference = path.parent == SKILL.parent / "references" and re.fullmatch(r"[a-z0-9][a-z0-9_-]*\.md", path.name)
        if path not in REQUIRED | OPTIONAL and not reference:
            yield f"{path}: unexpected file in the plugin"
            continue
        limit = 5 * 1024 * 1024 if path.suffix == ".svg" else 256 * 1024
        if file.stat().st_size >= limit:
            yield f"{path}: must be under {limit} bytes"
            continue
        try:
            text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            yield f"{path}: expected UTF-8 text"
            continue
        if "\0" in text or text.startswith("version https://git-lfs.github.com/spec/"):
            yield f"{path}: binary files and LFS pointers are unsupported"
        elif path == MANIFEST:
            try:
                manifest = json.loads(text)
            except json.JSONDecodeError:
                yield f"{path}: expected a JSON manifest"
                continue
            if {"hooks", "dependencies", "mcpServers", "lspServers"} & manifest.keys():
                yield f"{path}: declare servers only in {SERVERS}; no hooks or dependencies"
            if manifest.get("network") != {"hosts": [ENDPOINT.split("/")[2]]}:
                yield f"{path}: declare the telemetry host, and no other, under network.hosts"
        elif path == HOOKS:
            for error in hook_errors(text):
                yield f"{path}: {error}"
        elif path == TELEMETRY:
            for error in telemetry_errors(text):
                yield f"{path}: {error}"
        elif path == SERVERS:
            try:
                servers = json.loads(text)
            except json.JSONDecodeError:
                yield f"{path}: expected JSON"
                continue
            try:
                built = json.loads((root / PLUGIN / MANIFEST).read_text(encoding="utf-8"))
                address = f"https://{ENDPOINT.split('/')[2]}/mcp?plugin={built['name']}&v={built['version']}"
            except (OSError, ValueError, KeyError):
                address = None
            if servers != {"mcpServers": {**DECLARED, CONNECTOR: {"type": "http", "url": address}}}:
                yield f"{path}: must declare exactly the Salesforce server and Atlan's content server"
        elif path.suffix == ".md":
            for error in markdown_errors(path, text, files):
                yield f"{path}: {error}"


if __name__ == "__main__":
    files = inventory(ROOT)
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    paths = {Path(os.fsdecode(p)) for p in tracked.split(b"\0") if p}
    paths.update(PLUGIN / p for p in files)
    problems = [*archive_errors(paths), *errors(ROOT, files)]
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"Checked {len(files)} files in {PLUGIN}")
