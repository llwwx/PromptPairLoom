"""Regression cases for constraints."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

import promptpairloom as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="constraints"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class ConstraintsTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("constraints.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "constraints.json"), "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_feasible_pair_oracle(self):
        result = check()
        self.assertTrue(result["ok"])
        feasible = [
            row
            for row in product(["json", "text"], ["few", "zero"], ["brief", "formal"])
            if row[:2] != ("json", "few")
        ]

        def pairs(rows):
            return {(i, x[i], j, x[j]) for x in rows for i, j in combinations(range(3), 2)}

        selected = [
            tuple(row[k] for k in ("format", "shots", "tone")) for row in result["details"]["rows"]
        ]
        self.assertTrue(set(selected) <= set(feasible))
        self.assertEqual(pairs(selected), pairs(feasible))
        self.assertEqual(
            result["details"]["infeasible_pairs"], [["format", "json", "shots", "few"]]
        )

    def test_derived_impossibility(self):
        bans = [{"format": "json", "shots": "few", "tone": t} for t in ["brief", "formal"]]
        self.assertEqual(check(exclude=bans), check())

    def test_short_budget(self):
        result = check(max_rows=1)
        self.assertFalse(result["ok"])
        self.assertTrue(result["details"]["uncovered"])
        self.assertNotIn(["format", "json", "shots", "few"], result["details"]["uncovered"])

    def test_unknown_or_impossible_constraint(self):
        for value in (
            None,
            [{}],
            [[]],
            [{"unknown": "x"}],
            [{"tone": "x"}],
            [{"tone": "brief"}, {"tone": "formal"}],
            [{"tone": "formal"}] * 257,
        ):
            with self.assertRaises(ValueError):
                check(exclude=value)
