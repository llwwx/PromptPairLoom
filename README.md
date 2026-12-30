<div align="center">

<img src="assets/banner.svg" alt="PromptPairLoom · Build compact prompt experiments with explicit pairwise coverage." width="100%">

**Build a prompt test matrix that respects incompatible options.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PromptPairLoom/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

**One-minute check** · Python 3.11+ · Run from the checkout · Standard library only

Suppose the few-shot examples are plain text. Exclude `{"format":"json","shots":"few"}` so the generator never pairs those examples with JSON output. Six of eight configurations remain.

```bash
python promptpairloom.py examples/constraints.json --json
```

[Input](examples/constraints.json) → [Full report](examples/constraints.report.json) · `PASS` · exit `0`.

Reported `summary`

```json
{
  "full_factorial_rows": 8,
  "selected_rows": 5,
  "pairs_total": 11,
  "pairs_covered": 11,
  "feasible_rows": 6,
  "infeasible_pairs": 1
}
```

## Which pairs are actually missing?

Use `exclude` for up to 256 nonempty partial assignments. A row is removed if it matches **all** fields of **any** assignment. Keys and values must exist in `factors`. The 4,096-row limit applies before filtering. Removing every row is an input error.

The denominator `pairs_total` is the union of pairs found in the remaining full configurations. `details.infeasible_pairs` lists pairs that cannot occur. `details.uncovered` lists feasible pairs missed under `max_rows`. Only the second list triggers review. Every `rendered_prompts` entry uses a permitted row.

## Why PromptPairLoom?

- Two settings never appear together.
- A row cap leaves gaps.
- A template misses a factor.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · pairs_covered" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python promptpairloom.py examples/clean.json
python -m pip install .
promptpairloom examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
promptpairloom examples/flagged.json
```

<img src="assets/demo.svg" alt="PromptPairLoom terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Testing every combination of prompt variants grows exponentially. The greedy search picks feasible rows that cover the most remaining value pairs. It reports actual coverage when it reaches the row limit or covers all feasible pairs.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from promptpairloom import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_rows"] = 1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "full_factorial_rows": 8,
  "selected_rows": 1,
  "pairs_total": 12,
  "pairs_covered": 3
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
promptpairloom examples/clean.json --json > report.json
```

## Input and output

factors: mapping of 2–8 names to nonempty unique string choices; optional max_rows; Cartesian product limited to 4096. Optional template uses simple placeholders matching all factor names and returns rendered prompts.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `factors` | object (3) | object (3) |
| `template` | `Tone: {tone}. Examples: {shots}. Return {format}.` | `Tone: {tone}. Examples: {shots}. Return {format}.` |
| `max_rows` | — | `1` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `full_factorial_rows` | `8` | `8` |
| `selected_rows` | `4` | `1` |
| `pairs_total` | `12` | `12` |
| `pairs_covered` | `12` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
promptpairloom [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Greedy pairwise coverage is not guaranteed minimum-size and does not cover all higher-order interactions.

## Related projects

[microsoft/PICT](https://github.com/microsoft/pict) and [allpairspy](https://github.com/pairwise-testing/python-allpairspy) are mature pairwise generators. This small tool specializes in prompt rendering, a hard row cap, and an explicit list of uncovered value pairs.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
