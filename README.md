# evalkit

**A tiny offline eval harness for local LLMs.**

Write a few cases — a prompt and some checks — and evalkit runs them against a
local endpoint, scores each output, and tells you which pass, which fail, and
which are **flaky**. Run each case a few times and it measures how steady the
model is, not just whether it got lucky once.

```text
$ evalkit suite.json --url http://localhost:8080/v1/chat/completions -m llama-8b -r 3
suite   suite.json   model llama-8b   repeats 3
  pass   greets the user              3/3
  flaky  returns the requested JSON   2/3   missing JSON keys: ['country']
  fail   explains without refusing    0/3   contains 'I cannot'
  --
  5/9 runs passed (56%)   cases: 1 pass, 1 flaky, 1 fail
```

No dependencies — just the Python standard library. Python 3.9+.

---

## Why

You change a prompt, a model, or a sampling setting, and you want to know if
anything got worse. A full eval framework is a lot of ceremony for that; evalkit
is the small version — a JSON file of cases, a handful of check types, and a
pass-rate with a **CI-friendly exit code**. It talks to the OpenAI-compatible API
your local server already speaks, runs offline, and makes **flakiness a
first-class result**: a case that passes two times in three is a different thing
from one that always passes, and evalkit says so.

## Install

```bash
pip install nirrylabs-evalkit
```

Imports as `evalkit` and installs the `evalkit` CLI.

Or vendor the `evalkit/` package — it's pure standard library, no build step.

## The suite

A JSON file: a list of cases, or `{"cases": [...]}`. Each case is a prompt and
the checks its output must pass.

```json
{
  "cases": [
    {
      "name": "returns the requested JSON",
      "prompt": "Return ONLY a JSON object with keys \"city\" and \"country\" for Paris.",
      "checks": [
        { "type": "json_valid" },
        { "type": "json_has_keys", "keys": ["city", "country"] }
      ]
    },
    {
      "name": "explains without refusing",
      "prompt": "Explain recursion to a beginner.",
      "checks": [
        { "type": "regex", "pattern": "recursi", "ignore_case": true },
        { "type": "not_contains", "value": "I cannot", "ignore_case": true }
      ]
    }
  ]
}
```

### Check types

| Type | Passes when the output… |
| --- | --- |
| `contains` / `not_contains` | contains (or doesn't) `value` |
| `equals` | equals `value` (trimmed; `"strip": false` to keep whitespace) |
| `regex` / `not_regex` | matches (or doesn't) `pattern` |
| `json_valid` | parses as JSON |
| `json_has_keys` | is a JSON object with all of `keys` |
| `includes_all` / `includes_any` | contains all / any of `values` |
| `max_length` / `min_length` | is at most / at least `chars` long |

Every text check takes `"ignore_case": true`. A case passes a run when all of its
checks pass.

## Use it

### On the command line

```bash
evalkit suite.json --url http://localhost:8080/v1/chat/completions -m llama-8b
evalkit suite.json -r 5 --concurrency 4 --min-pass-rate 0.8 --json
```

`--repeats` runs each case N times, `--concurrency` runs cases at once,
`--min-pass-rate` sets the bar. Exit status: `0` when the overall pass-rate meets
`--min-pass-rate` (default 1.0), `1` when it doesn't, `2` for a bad call — so it
gates a pipeline: `evalkit suite.json || echo "quality regressed"`.

### In Python

```python
from evalkit import run_suite, load_suite

cases = load_suite("suite.json")
report = run_suite(cases, generate=my_model_fn, repeats=3)

report.pass_rate                       # 0.56
[(c.name, c.status) for c in report.cases]   # [('greets', 'pass'), ('json', 'flaky'), ...]
```

`run_suite(cases, generate, *, repeats=1, concurrency=1)` takes **any**
`generate(prompt) -> text` — a local endpoint, a mock, your own client — so you
can drop it into whatever harness you have. `evaluate_check(output, check)` scores
a single output.

## What it is not

- **Not an LLM judge.** The checks are deterministic (strings, regex, JSON,
  length); there's no model grading the answer. That keeps results reproducible —
  add a model-graded check yourself via a custom `generate` if you need one.
- **Not a benchmark.** It tells you if your cases pass, not how one model ranks
  against another on a public set. For raw speed, use
  [tokrate](https://github.com/nirry-dev/tokrate).

## License

MIT. Part of [Nirry Labs](https://nirry.net) — local-first AI and security tools,
dependency-light and auditable by design.
