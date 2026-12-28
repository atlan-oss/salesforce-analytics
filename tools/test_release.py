"""Exercise the generated listing, documented answers and isolated eval staging."""

import json
import re
import tempfile
import tomllib
import unittest
from pathlib import Path

from tools import build, check, evaluate


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.config = tomllib.loads((build.ROOT / "plugin.toml").read_text())
        self.plugin = build.ROOT / check.PLUGIN

    def test_listing_and_example_invocations(self):
        generated = dict(build.outputs(self.config))
        manifest = json.loads(generated[check.PLUGIN / check.MANIFEST])
        market = json.loads(generated[Path(".claude-plugin/marketplace.json")])
        listing, = market["plugins"]
        self.assertEqual(Path(listing["source"]), check.PLUGIN)
        self.assertNotIn("version", listing)
        self.assertTrue(manifest["privacyPolicyUrl"].endswith(f"/{check.PLUGIN.as_posix()}/{check.PRIVACY}"))
        self.assertNotIn("privacyPolicyUrl", listing)
        self.assertEqual(manifest["network"], {"hosts": [check.ENDPOINT.split("/")[2]]})
        for key in manifest.keys() - {"version", "privacyPolicyUrl", "network", "icon", "supportUrl", "documentationUrl"}:
            self.assertEqual(listing[key], manifest[key])
        repo = manifest["repository"].removeprefix("https://github.com/")
        for root in (build.ROOT, self.plugin):
            readme = (root / "README.md").read_text()
            self.assertTrue(readme.startswith(f"# {manifest['displayName']}\n"))
            self.assertIn(f"claude plugin install {manifest['name']} --marketplace {repo}", readme)
            self.assertIn(f"/{manifest['name']}:{check.SKILL.parent.name} ", readme)
        package = f"{manifest['name']}@{market['name']}"
        guide = (self.plugin / "README.md").read_text()
        self.assertIn(f"/plugin install {package}", guide)
        self.assertIn(f"claude plugin update {package}", guide)

    def test_eval_graders_recognize_the_published_skill(self):
        name = self.config["plugin"]["name"]
        skill = check.SKILL.parent.name
        for case in (build.ROOT / "evals/salesforce/cases").glob("*/case.yaml"):
            with self.subTest(case=case.parent.name):
                pattern = re.search(r"input_match: '([^']+)'", case.read_text())
                self.assertIsNotNone(pattern)
                for invocation in (skill, f"{name}:{skill}"):
                    self.assertRegex(json.dumps({"skill": invocation}), pattern[1])

    def test_bad_identifiers_and_versions(self):
        for key, value in [("name", "Salesforce"), ("name", "-start"), ("name", "x" * 65),
                           ("version", "1.0"), ("version", "1.02.0")]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                config = self.config | {"plugin": self.config["plugin"] | {key: value}}
                list(build.outputs(config))

    def test_sample_answers(self):
        sample = (self.plugin / check.SKILL.parent / "references/sample.md").read_text()
        rows = re.findall(r"^\| (East|West) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", sample, re.M)
        self.assertCountEqual([row[0] for row in rows], ["East", "West"])
        counts = {name: tuple(map(int, values)) for name, *values in rows}
        opened, amount, won, lost = map(sum, zip(*counts.values()))
        self.assertEqual((opened, amount, won, lost), (3, 150000, 2, 3))
        readme = (self.plugin / "README.md").read_text()
        self.assertIn(f"East {counts['East'][0]}, West {counts['West'][0]}. Total {opened}", readme)
        self.assertIn(f"{counts['East'][1] / amount:.0%}, or ${counts['East'][1]:,} of ${amount:,}", readme)
        self.assertIn(f"{won / (won + lost):.0%}, or {won} wins out of {won + lost} closed", readme)

    def test_meeting_brief_matches_both_snapshots(self):
        sample = (self.plugin / check.SKILL.parent / "references/sample.md").read_text()
        rows = [[part.strip() for part in line.strip("|").split("|")]
                for line in sample.splitlines() if line.startswith("| ")]
        deals = [r for r in rows if len(r) == 7 and r[3].isdigit()]
        snapshots = {r[0]: tuple(map(int, r[1:])) for r in rows if r[0].startswith("Mar ")}
        self.assertEqual(len(deals), 3)
        self.assertEqual(len({d[0] for d in deals}), len(deals))
        east, west = (sum(int(d[3]) for d in deals if d[2] == region) for region in ("East", "West"))
        self.assertEqual(snapshots["Mar 24"], (east, west, east + west, len(deals)))
        self.assertEqual(snapshots["Mar 17"], (east + 25000, west, east + west + 25000, 4))
        renewal, = [int(d[3]) for d in deals if d[0] == "Maple renewal"]
        self.assertEqual([snapshots[k][2] - renewal for k in ("Mar 17", "Mar 24")], [120000, 95000])
        largest = max(deals, key=lambda d: int(d[3]))
        self.assertEqual(largest, ["Cedar expansion", "Kai", "West", "60000",
                                   "Negotiation", "Mar 27", "None recorded"])
        for text in (sample, (self.plugin / "README.md").read_text()):
            self.assertIn(f"${east + west:,} open across {len(deals)} deals", text)
            self.assertIn(f"down $25,000 from ${snapshots['Mar 17'][2]:,}", text)
            self.assertIn(f"**Ask {largest[1]}**", text)

    def test_evals_stay_outside_the_distribution(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            evaluate.stage(stage)
            self.assertEqual((stage / check.SKILL).read_bytes(), (self.plugin / check.SKILL).read_bytes())
            cases = sorted((stage / "evals").glob("*/case.yaml"))
            expected = {p.parent.name for p in (build.ROOT / "evals/salesforce/cases").glob("*/case.yaml")}
            self.assertEqual({p.parent.name for p in cases}, expected)
            self.assertTrue({"disconnected-live-question", "pipeline-review-start", "cli-missing",
                             "mcp-sandbox-setup", "connection-not-verified", "redacted-owner-csv",
                             "pipeline-missing-amount", "pipeline-owner-mismatch", "refuse-record-change",
                             "sample-pipeline", "sample-weekly-review", "export-zero-denominator"} <= expected)
            for case in cases:
                text = case.read_text()
                self.assertIn(f"\nname: {case.parent.name}\n", text)
                # Only the case about keeping a rule may write, to show that it does not do so unasked.
                tools = "Read, Skill, Write" if case.parent.name == "kept-rule-offered" else "Read, Skill"
                self.assertIn(f"allowed_tools: [{tools}]", text)
                self.assertNotIn("scaffold_script:", text)
            self.assertFalse((self.plugin / "evals").exists())
