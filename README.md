# PromptPairLoom

**Build compact prompt experiments with explicit pairwise coverage.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Testing every combination of prompt variants grows exponentially. Greedy set cover chooses candidate rows covering all factor-value pairs and verifies actual coverage.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
promptpairloom examples/clean.json
promptpairloom examples/flagged.json --json
```

Or run without installing: `python promptpairloom.py examples/clean.json`.

## Input contract

factors: mapping of 2–8 names to nonempty unique string choices; optional max_rows; Cartesian product limited to 4096. Optional template uses simple placeholders matching all factor names and returns rendered prompts. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from promptpairloom import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
full_factorial_rows: 8
selected_rows: 4
pairs_total: 12
pairs_covered: 12
exit: 0
```
### Flagged fixture

```text
full_factorial_rows: 8
selected_rows: 1
pairs_total: 12
pairs_covered: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Related projects

[microsoft/PICT](https://github.com/microsoft/pict) and [allpairspy](https://github.com/pairwise-testing/python-allpairspy) are mature pairwise generators. This small tool specializes in prompt rendering, a hard row cap, and an explicit list of uncovered value pairs.

## Limits

Greedy pairwise coverage is not guaranteed minimum-size and does not cover all higher-order interactions.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
