import unittest
from pathlib import Path

from access_review import analyze, instant, load


class TestReport(unittest.TestCase):
    def setUp(self):
        self.rows = load(Path(__file__).with_name("sample.csv"))
        self.now = instant("2026-12-01T12:00Z")

    def test_sample(self):
        out = analyze(self.rows, self.now)
        self.assertEqual(len(out["findings"]), 3)
        self.assertEqual(out["accounts"], 4)
        self.assertEqual(out["findings"][1]["status"], "departed")
        self.assertEqual(out["findings"][2]["days_since_use"]["admin"], 90)

    def test_invalid_export(self):
        rows = self.rows
        rows[1]["team"] = "other"
        with self.assertRaises(ValueError):
            analyze(rows, self.now)

    def test_offset_equivalence(self):
        other = instant("2026-12-01T07:00-05:00")
        self.assertEqual(analyze(self.rows, self.now), analyze(self.rows, other))

    def test_clean_case(self):
        self.assertEqual(analyze([self.rows[3]], self.now)["findings"], [])
