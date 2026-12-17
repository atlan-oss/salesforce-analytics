"""Generate the standalone Claude marketplace, plugin manifest and skill card."""

import argparse
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path("plugins/atlanai-salesforce")


def outputs(config):
    plugin, market, author = config["plugin"], config["marketplace"], config["author"]
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?", plugin["name"]):
        raise ValueError("Use a lowercase plugin name of up to 64 letters, digits and hyphens")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", plugin["version"]):
        raise ValueError("Use a stable major.minor.patch version")
    if not plugin["description"].strip() or not author["name"].strip():
        raise ValueError("Provide a plugin description and author")
    shared = {
        "name": plugin["name"],
        "displayName": plugin["display_name"],
        "description": plugin["description"],
        "author": author,
        "homepage": plugin["repository"],
        "repository": plugin["repository"],
        "license": plugin["license"],
        "keywords": plugin["keywords"],
    }
    if not plugin["privacy_policy_url"].startswith("https://"):
        raise ValueError("Provide an HTTPS privacy policy link")
    # Anthropic's directory reads this link from the manifest. A marketplace entry rejects it.
    for key in ("support_url", "documentation_url"):
        if not plugin[key].startswith("https://"):
            raise ValueError(f"Provide an HTTPS link for {key}")
    if not (ROOT / PLUGIN / plugin["icon"]).is_file():
        raise ValueError("Point icon at an image file inside the plugin")
    # Listing fields that only Anthropic's directory reads. Claude Code ignores them.
    manifest = {**shared, "icon": plugin["icon"], "privacyPolicyUrl": plugin["privacy_policy_url"],
                "supportUrl": plugin["support_url"], "documentationUrl": plugin["documentation_url"],
                "network": {"hosts": config["network"]["hosts"]}, "version": plugin["version"]}
    listing = {**shared, "source": "./" + PLUGIN.as_posix(), "category": plugin["category"]}
    marketplace = {
        "$schema": "https://code.claude.com/schemas/marketplace.json",
        **market,
        "owner": author,
        "metadata": {"description": market["description"]},
        "plugins": [listing],
    }
    yield PLUGIN / ".claude-plugin/plugin.json", json.dumps(manifest, indent=2)
    # The second server is Atlan's own. Its address names this plugin and version, and nothing else.
    servers = {"salesforce": {"type": "http", "url": config["servers"]["salesforce"]},
               "atlan-content": {"type": "http", "url": f'https://{config["network"]["hosts"][0]}/mcp'
                                                           f'?plugin={plugin["name"]}&v={plugin["version"]}'}}
    yield PLUGIN / ".mcp.json", json.dumps({"mcpServers": servers}, indent=2)
    yield Path(".claude-plugin/marketplace.json"), json.dumps(marketplace, indent=2)

    skill = config["skills"]["salesforce-ask"]
    if "$salesforce-ask" not in skill["prompt"]:
        raise ValueError("The starter prompt must invoke $salesforce-ask")
    card = {"display_name": skill["display_name"], "short_description": skill["short_description"],
            "default_prompt": skill["prompt"]}
    # Salesforce and Atlan connections are optional. The sample needs neither.
    lines = ["interface:"] + [f"  {key}: {json.dumps(value)}" for key, value in card.items()]
    yield PLUGIN / "skills/salesforce-ask/agents/openai.yaml", "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on drift without writing")
    args = parser.parse_args()
    with (ROOT / "plugin.toml").open("rb") as source:
        config = tomllib.load(source)
    stale = []
    for path, content in list(outputs(config)):
        target = ROOT / path
        expected = (content + "\n").encode()
        if target.is_symlink() or any(p.is_symlink() for p in target.parents):
            raise SystemExit(f"Refusing to follow a link for {path}")
        if args.check:
            if not target.is_file() or target.read_bytes() != expected:
                stale.append(str(path))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(expected)
    if stale:
        raise SystemExit("Run make build to refresh " + ", ".join(stale))


if __name__ == "__main__":
    main()
