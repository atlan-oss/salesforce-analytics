"""Regression cases for the offline plugin checks. Run with python3 -m unittest tools.test_check."""

import unittest
from pathlib import Path
from unittest.mock import patch

from tools import check


class PackageChecks(unittest.TestCase):
    def test_archive_paths(self):
        paths = [Path("foo/file"), Path("FOO/other"), Path("docs/CON.md"), Path("bad:file")]
        errors = list(check.archive_errors(paths))
        self.assertEqual(len(errors), 3)
        self.assertIn("case collision", errors[0])

    def test_tracked_modes_and_new_files(self):
        listing = (b"plugins/atlanai-salesforce/README.md\0"
                   b"120000 abc123 0\tplugins/atlanai-salesforce/LICENSE\0"
                   b"160000 abc123 0\tplugins/atlanai-salesforce/vendor\0")
        with patch("subprocess.check_output", return_value=listing):
            files = check.inventory(check.ROOT)
        self.assertIsNone(files[Path("README.md")])
        errors = list(check.errors(check.ROOT, files))
        self.assertEqual(sum("no links" in e for e in errors), 2)

    def test_directory_file_limit(self):
        files = {Path(str(i)): None for i in range(513)}
        self.assertIn("maximum 512", next(check.errors(check.ROOT, files)))

    def test_readme_does_not_count_fenced_code(self):
        for fence in ("```", "~~~"):
            text = f"Intro\n{fence}sh\n" + "sample " * 50 + f"\n{fence}\n"
            errors = list(check.markdown_errors(Path("README.md"), text, {}))
            self.assertIn("40 words", errors[0])

    def test_reference_links_stay_in_the_package(self):
        path = check.SKILL.parent / "references/example.md"
        text = "[OK](../SKILL.md#intro) [Bad](missing.md) [Outside](../../../../README.md)"
        self.assertEqual(len(list(check.markdown_errors(path, text, {check.SKILL}))), 2)

    def test_skill_contract(self):
        text = '---\nname: salesforce-ask\ndescription: "Use for sales. Not for writes."\n---\nRead the request.\n'
        self.assertFalse(list(check.markdown_errors(check.SKILL, text, {})))
        for bad in (text.split("Read the request.")[0], text.replace("sales.", "<sales>"),
                    text.replace("Use for", "For"), text.replace("sales.", "x" * 251),
                    text.replace("name:", "hooks:\nname:"), text + "x" * 9216, text + "\n" * 500):
            self.assertTrue(list(check.markdown_errors(check.SKILL, bad, {})))
