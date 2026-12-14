"""Check the two documented pipeline queries on synthetic data, without Salesforce."""

import re
import sqlite3
import unittest

from tools.check import PLUGIN, ROOT, SKILL


class OwnerQueries(unittest.TestCase):
    def setUp(self):
        guide = (ROOT / PLUGIN / SKILL.parent / "references/soql.md").read_text()
        self.by_owner, self.total = re.findall(r"```sql\n(.*?)\n```", guide, re.S)[:2]
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("""
            CREATE TABLE Opportunity (
                Id INTEGER PRIMARY KEY, OwnerId INTEGER, OwnerName TEXT,
                Amount INTEGER, IsClosed INTEGER, CloseDate TEXT
            )
        """)

    def run_examples(self, rows):
        self.db.executemany(
            "INSERT INTO Opportunity (OwnerId, OwnerName, Amount, IsClosed, CloseDate) "
            "VALUES (?, ?, ?, ?, ?)", rows
        )
        self.db.execute("PRAGMA query_only = ON")

        def query(soql):
            # Flatten the owner relationship and expand the fixture's fiscal quarter.
            sql = soql.replace("Owner.Name", "OwnerName").replace(
                "= THIS_FISCAL_QUARTER", "BETWEEN :start AND :end"
            )
            return self.db.execute(sql, {"start": "2026-01-01", "end": "2026-03-31"}).fetchall()

        return query(self.by_owner), query(self.total)

    def test_duplicate_names_missing_amount_and_scope(self):
        owners, total = self.run_examples([
            (1, "Rep A", 40000, False, "2026-01-01"),
            (1, "Rep A", None, False, "2026-02-12"),
            (2, "Rep A", 55000, False, "2026-03-31"),
            (3, "Rep B", 25000, False, "2026-02-16"),
            (1, "Rep A", 90000, True, "2026-02-12"),
            (2, "Rep A", 90000, False, "2025-12-31"),
            (3, "Rep B", 90000, False, "2026-04-01"),
        ])
        self.assertCountEqual(owners, [
            (1, "Rep A", 2, 1, 40000),
            (2, "Rep A", 1, 1, 55000),
            (3, "Rep B", 1, 1, 25000),
        ])
        self.assertEqual(total, [(4, 3, 120000)])

    def test_zero_is_priced_and_blank_is_unknown(self):
        owners, total = self.run_examples([
            (1, "Rep A", 0, False, "2026-02-01"),
            (2, "Rep B", None, False, "2026-02-01"),
        ])
        self.assertCountEqual(owners, [(1, "Rep A", 1, 1, 0), (2, "Rep B", 1, 0, None)])
        self.assertEqual(total, [(2, 1, 0)])

    def test_empty_scope_has_no_owner_rows(self):
        owners, total = self.run_examples([])
        self.assertEqual(owners, [])
        self.assertEqual(total, [(0, 0, None)])

    def test_no_top_fifty_cutoff(self):
        owners, total = self.run_examples(
            (i, f"Rep {i}", 100, False, "2026-02-01") for i in range(1, 52)
        )
        self.assertEqual(len(owners), 51)
        self.assertEqual(total, [(51, 51, 5100)])
