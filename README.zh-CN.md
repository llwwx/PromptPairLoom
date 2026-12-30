<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PromptPairLoom/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="PromptPairLoom · 精简用例，覆盖所有可行组合对" width="100%">

**按语气、示例和输出格式生成精简提示词用例，避开禁用组合并核对可行的成对覆盖。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

若少样本示例只有纯文本版，可排除 `{"format":"json","shots":"few"}`。生成器会跳过该组合，原有 8 种配置剩下 6 种。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python promptpairloom.py examples/constraints.json --json
```

[输入](examples/constraints.json) → [完整报告](examples/constraints.report.json)，`PASS`，退出码 `0`。

<img src="assets/concept.zh-CN.svg" alt="5 条提示词覆盖 11 对可行组合。few 与 json 的搭配被明确禁用。" width="100%">

> 把 `infeasible_pairs` 与 `uncovered` 分开看，后者才是可以测试但还未覆盖的组合。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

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

</details>

## 哪些取值对确实漏测？

在 `exclude` 中填写至多 256 条非空局部配置。候选行只要匹配**任意一条配置的全部字段**就会被剔除。字段和取值必须出现在 `factors` 中。4,096 行上限按筛选前的组合数计算。全部剔除时返回输入错误。

分母 `pairs_total` 是剩余完整配置所含取值对的并集。`details.infeasible_pairs` 列出无法出现的取值对，`details.uncovered` 列出受 `max_rows` 限制未覆盖的可行取值对。只有后者会触发复核。`rendered_prompts` 均由允许的行渲染。

## 为什么用 PromptPairLoom

- 两种设置从未同时出现。
- 行数上限留下缺口。
- 模板遗漏因素。

## 工作原理

从允许的提示词组合中，每次贪心选择能覆盖最多剩余取值对的一行。达到预算或完成覆盖后，按实际选择的行核对覆盖情况。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python promptpairloom.py examples/clean.json
python -m pip install .
promptpairloom examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
promptpairloom examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PromptPairLoom 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "full_factorial_rows": 8,
  "selected_rows": 1,
  "pairs_total": 12,
  "pairs_covered": 3
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
promptpairloom examples/clean.json --json > report.json
```

## 输入与输出

`factors` 含 2 到 8 个因素，每个因素的选项是互不重复的非空字符串。筛选前最多允许 4,096 个组合。可用 `max_rows` 限制生成行数。提供 `template` 时，只允许简单占位符，名称集合必须与全部因素名一致，输出中会附上渲染后的提示词。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `factors` | 对象 (3) | 对象 (3) |
| `template` | `Tone: {tone}. Examples: {shots}. Return {format}.` | `Tone: {tone}. Examples: {shots}. Return {format}.` |
| `max_rows` | — | `1` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `full_factorial_rows` | `8` | `8` |
| `selected_rows` | `4` | `1` |
| `pairs_total` | `12` | `12` |
| `pairs_covered` | `12` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
promptpairloom [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

贪心算法不保证行数最少。覆盖所有可行的取值对也不能保证覆盖三个或更多因素的联合取值。

## 相关项目

[Microsoft PICT](https://github.com/microsoft/pict) 和 [allpairspy](https://github.com/pairwise-testing/python-allpairspy) 都能生成两两组合测试用例。PromptPairLoom 侧重提示词渲染，严格限制生成行数，并列出仍未覆盖的可行取值对。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
