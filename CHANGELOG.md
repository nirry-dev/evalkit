# Changelog

All notable changes to evalkit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] — 2026-12-29

### Fixed
- `checks.evaluate_check`: catch `(KeyError, TypeError, ValueError, re.error)` and
  return `(False, "invalid check ...")` instead of crashing the suite run on
  malformed check definitions or invalid regular expressions.
- `cli.main`: validate that `--min-pass-rate` is finite and in `[0.0, 1.0]`, and
  exit with code `2` when `--api-key-env` is specified and the environment variable
  is unset or empty.
- `runner.load_suite`: catch `UnicodeDecodeError` and raise `SuiteError`.

## [0.1.0] — 2026-11-01

First release.

### Added
- `run_suite(cases, generate, *, repeats, concurrency)` — run each case through a
  `generate(prompt) -> text` function, score it, and return a `Report` with each
  case marked pass / flaky / fail plus the overall pass-rate. `load_suite(path)`
  reads a JSON suite; `evaluate_check(output, check)` scores one output.
- Deterministic check types: `contains` / `not_contains`, `equals`, `regex` /
  `not_regex`, `json_valid`, `json_has_keys`, `includes_all` / `includes_any`,
  `max_length` / `min_length` — all with `ignore_case`.
- A `evalkit` command-line tool: a JSON suite against any OpenAI-compatible
  endpoint, with `--repeats`, `--concurrency`, `--min-pass-rate`, `--json`, and a
  CI-friendly exit code. Also `python -m evalkit`. Ships `example.suite.json`.
- Pure standard library.
