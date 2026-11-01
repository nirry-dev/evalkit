# Contributing to evalkit

Thanks for taking a look. evalkit is deliberately small — a suite of cases, a set
of deterministic checks, a pass-rate — and the aim is to keep it that way.

## Good contributions

A new **check type** that's genuinely reusable (and deterministic); a clearer
failure reason; support for a suite shape people actually write. A real case
evalkit scores wrong, with the suite and the output.

## Ground rules

- **Standard library only.** No runtime dependencies. Tests use `unittest`.
- **Checks stay deterministic.** The same output and check must always give the
  same result — no model in the loop. (Want model grading? Do it in your own
  `generate`.)
- **Every change comes with a test.** Each check is tested directly
  (`tests/test_checks.py`), the runner with a fake `generate`
  (`tests/test_runner.py`), and the CLI against a local echo server
  (`tests/test_cli.py`), so the suite needs no model and no network.

## Running the tests

```bash
python -m unittest discover -s tests -t .
```

No install needed — the tests import the package from the repo root.

## Scope

In: the harness, the check types, and the report. Out: being a benchmark leaderboard
or an LLM-as-judge framework — see "What it is not" in the README. Security reports
go to **info@nirry.net** — see [SECURITY.md](SECURITY.md).
