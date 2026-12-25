"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PromptPairLoom"
TAGLINE = "Build compact prompt experiments with explicit pairwise coverage."


def analyze(data, base_dir):
    from itertools import combinations, product

    factors = data["factors"]
    if not isinstance(factors, dict) or not 2 <= len(factors) <= 8:
        raise ValueError("need 2–8 factors")
    keys = sorted(factors)
    levels = []
    for k in keys:
        vs = factors[k]
        if (
            not isinstance(vs, list)
            or not vs
            or any(not isinstance(v, str) or not v for v in vs)
            or len(set(vs)) != len(vs)
        ):
            raise ValueError("invalid factor levels")
        levels.append(sorted(vs))
    size = math.prod(map(len, levels))
    if size > 4096:
        raise ValueError("Cartesian product exceeds 4096")
    limit = integer(data.get("max_rows", size), 1, size)
    pairs = list(combinations(range(len(keys)), 2))
    candidates = []
    for row in product(*levels):
        coverage = {(i, row[i], j, row[j]) for i, j in pairs}
        candidates.append((row, coverage))
    universe = set().union(*(p for _, p in candidates))
    left = set(universe)
    chosen = []
    while left and len(chosen) < limit:
        best = max(range(len(candidates)), key=lambda i: len(candidates[i][1] & left))
        row, cover = candidates.pop(best)
        if not cover & left:
            break
        chosen.append(dict(zip(keys, row, strict=True)))
        left -= cover
    details = {
        "rows": chosen,
        "uncovered": [[keys[i], a, keys[j], b] for i, a, j, b in sorted(left)],
    }
    if "template" in data:
        import re
        from string import Formatter

        template = data["template"]
        if not isinstance(template, str):
            raise ValueError("template must be text")
        fields = set()
        for _, field, spec, conversion in Formatter().parse(template):
            if field is not None:
                if not re.fullmatch(r"[A-Za-z_]\w*", field, re.ASCII) or spec or conversion:
                    raise ValueError("template only permits simple placeholders")
                fields.add(field)
        if fields != set(keys):
            raise ValueError("template fields must match factor names")
        details["rendered_prompts"] = [template.format_map(row) for row in chosen]
    return report(
        not left,
        {
            "full_factorial_rows": size,
            "selected_rows": len(chosen),
            "pairs_total": len(universe),
            "pairs_covered": len(universe) - len(left),
        },
        details,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
