"""Check the documented setup commands and probes without invoking either client."""

import re
import sqlite3
import unittest
from contextlib import closing

from tools.check import PLUGIN, ROOT, SKILL


GUIDES = ROOT / PLUGIN / SKILL.parent / "references"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        self.mcp = (GUIDES / "mcp.md").read_text()
        self.cli = (GUIDES / "cli.md").read_text()
        self.setup = (GUIDES / "onboarding.md").read_text()

    def test_mcp_is_limited_to_sobject_reads(self):
        base = "https://api.salesforce.com/platform/mcp/v1"
        commands = re.findall(r"^(Production|Sandbox)\b.*\n\n    (claude mcp .+)$", self.mcp, re.M)
        self.assertEqual(commands, [
            ("Production", f"claude mcp add --web salesforce-reads {base}/platform/sobject-reads"),
            ("Sandbox", f"claude mcp add --web salesforce-reads-sandbox {base}/sandbox/platform/sobject-reads"),
        ])
        self.assertEqual(self.mcp.count("claude mcp add "), len(commands))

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
