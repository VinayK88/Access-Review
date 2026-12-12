import unittest
import json
from pathlib import Path

import analysis_engine as engine
from benchmark import report, run
from studio import NOW


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run(dict(as_of=NOW.isoformat(), **engine.demo()))

    def test_published_results(self):
        fixture = Path(__file__).with_name("metrics.json")
        self.assertEqual(self.result["metrics"], json.loads(fixture.read_text()))

    def test_report_escaping(self):
        page = report({"metrics": {}, "evidence": [{"test": "<svg onload=bad>"}]}, "Demo")
        self.assertNotIn("<svg onload", page)

    def test_redundant_paths(self):
        paths = engine.expand({"a": ["x"], "b": ["x"], "y": []})
        action = engine.plan({"a", "b", "y"}, paths, [["x", "y"]], {"y"})
        self.assertEqual(action[2], ["a", "b"])

    def test_impossible(self):
        paths = engine.expand({"role": ["x", "y"]})
        self.assertIsNone(engine.plan({"role"}, paths, [["x", "y"]], {"x"}))

    def test_cycle(self):
        with self.assertRaises(ValueError):
            engine.expand({"a": ["b"], "b": ["a"]})

    def test_transitive(self):
        self.assertEqual(engine.expand({"a": ["b"], "b": ["c"]})["a"]["c"], ["a", "b", "c"])
