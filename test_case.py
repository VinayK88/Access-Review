import json
import unittest

from case_study import ROOT, evaluate_fixture


class CaseTest(unittest.TestCase):
    def test_decision(self):
        policy = json.loads((ROOT / "case.json").read_text())
        result = evaluate_fixture(policy)
        rows = result["evidence"]
        self.assertEqual(result["metrics"]["Direct conflicts"], 0)
        self.assertEqual(rows[0]["user"], "agent-17")
        self.assertEqual(rows[0]["review"]["remove_direct"], ["shift_lead"])
