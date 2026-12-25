import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from promptpairloom import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "promptpairloom",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "promptpairloom", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_full_coverage(self):
        r = analyze(GOOD, ROOT)
        self.assertEqual(r["summary"]["pairs_covered"], 12)
        self.assertEqual(r["summary"]["selected_rows"], 4)

    def test_uncovered(self):
        self.assertEqual(len(analyze(BAD, ROOT)["details"]["uncovered"]), 9)

    def test_duplicate_level(self):
        with self.assertRaises(ValueError):
            analyze({"factors": {"a": ["x", "x"], "b": ["y"]}}, ROOT)

    def test_independent_pairwise_oracle(self):
        from itertools import combinations, product

        factors = {"a": ["1", "2"], "b": ["1", "2", "3"], "c": ["1", "2"], "d": ["1", "2", "3"]}
        r = analyze({"factors": factors}, ROOT)
        self.assertTrue(r["ok"])
        for a, b in combinations(factors, 2):
            actual = {(row[a], row[b]) for row in r["details"]["rows"]}
            self.assertEqual(actual, set(product(factors[a], factors[b])))

    def test_rendered_prompts(self):
        r = analyze(GOOD, ROOT)
        self.assertEqual(len(r["details"]["rendered_prompts"]), r["summary"]["selected_rows"])
        self.assertTrue(all("Tone:" in p for p in r["details"]["rendered_prompts"]))

    def test_reject_object_access(self):
        with self.assertRaises(ValueError):
            analyze(dict(GOOD, template="{tone.__class__} {shots} {format}"), ROOT)
