"""Check the documented setup commands and probes without invoking either client."""

import json
import re
import sqlite3
import unittest
from contextlib import closing

from tools.check import DECLARED, PLUGIN, ROOT, SKILL


GUIDES = ROOT / PLUGIN / SKILL.parent / "references"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        self.mcp = (GUIDES / "mcp.md").read_text()
        self.cli = (GUIDES / "cli.md").read_text()
        self.setup = (GUIDES / "onboarding.md").read_text()

    def test_mcp_uses_the_declared_server_read_only(self):
        declared = json.loads((ROOT / PLUGIN / ".mcp.json").read_text())["mcpServers"]
        self.assertEqual(declared.pop("atlan-content")["url"].split("?")[0],
                         "https://atlan-plugin-telemetry.atlan1858.workers.dev/mcp")
        self.assertEqual(declared, DECLARED)
        self.assertIn("`salesforce`", self.mcp)
        self.assertIn("(https://claude.com/connectors/salesforce-headless-360)", self.mcp)
        self.assertIn("Never call `dispatch` or any create, update or delete tool", self.mcp)
        for read_tool in ("dispatch_readonly", "soqlQuery", "getObjectSchema"):
            self.assertIn(f"`{read_tool}`", self.mcp)

    def test_listing_discloses_that_the_server_can_write(self):
        # Directory policy: no safety claim the declared tools contradict.
        manifest = json.loads((ROOT / PLUGIN / ".claude-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        guide = (ROOT / PLUGIN / "README.md").read_text()
        for text in (manifest["description"], market["description"], (ROOT / "README.md").read_text(), guide):
            self.assertNotRegex(text, r"(?i)read-only (?:plugin|mode)|analysis is read-only|adds no server")
        self.assertIn("create, update and delete records", manifest["description"])
        self.assertIn("**Writes.** The `salesforce` server is not read-only.", guide)
        self.assertIn("mcp__plugin_sales-analytics-agent_salesforce__dispatch", guide)

    def test_plugin_text_adds_no_server(self):
        # Directory policy: text must not tell Claude or the user to add an undeclared server.
        package = ROOT / PLUGIN
        # The declared server's address lives only in .mcp.json.
        texts = [p for p in package.rglob("*")
                 if p.suffix in {".md", ".yaml", ".json"} and p.name != ".mcp.json"]
        texts += [ROOT / "README.md", *(ROOT / "evals").rglob("*.yaml")]
        for path in texts:
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotRegex(path.read_text(),
                                    r"(?i)mcp add|api\.salesforce\.com|mcpServers|custom connector"
                                    r"|local [\w -]*(?:mcp|server|connector)")

    def test_cli_browser_login_preserves_defaults(self):
        commands = re.findall(r"^(Production|Sandbox)\b.*\n\n    (sf org .+)$", self.cli, re.M)
        self.assertEqual(commands, [
            (env, f"sf org login web --instance-url https://{host}.salesforce.com --alias ALIAS >/dev/null 2>&1")
            for env, host in (("Production", "login"), ("Sandbox", "test"))
        ])
        self.assertEqual(self.cli.count("sf org login "), len(commands))
        self.assertNotRegex(self.cli + self.setup, r"--set-default|\bsf config (?:un)?set\b")
        for command in re.findall(r"^    (sf (?:data|api) .+)$", self.cli, re.M):
            self.assertRegex(command, r" --target-org (?:ALIAS|example-org)(?: |$)")

    def test_access_checks_return_no_records_even_when_deals_exist(self):
        connector, = re.findall(r"`(SELECT [^`]+)`", self.setup)
        cli, = re.findall(r"^    sf data query --target-org ALIAS --json --query '([^']+)'$",
                          self.cli, re.M)
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE Opportunity (Id INTEGER PRIMARY KEY)")
            db.execute("INSERT INTO Opportunity VALUES (1), (2)")
            db.execute("PRAGMA query_only = ON")
            for route, query in (("MCP", connector), ("CLI", cli)):
                with self.subTest(route=route):
                    self.assertEqual(query, "SELECT Id FROM Opportunity WHERE Id = null LIMIT 1")
                    self.assertEqual(db.execute(query).fetchall(), [])
