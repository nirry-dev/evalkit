"""Run a suite of cases against a model and roll the results up into a report.

A *case* is ``{"name", "prompt", "checks": [...]}``. The runner calls a
``generate(prompt) -> text`` function for each case — once, or *repeats* times to
see how steady the model is — scores the output against the case's checks, and
reports each case as pass / flaky / fail plus the overall pass-rate.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

from .checks import evaluate_check

__all__ = ["run_suite", "load_suite", "Report", "CaseReport", "RunResult", "SuiteError"]

Generate = Callable[[str], str]


class SuiteError(ValueError):
    """A suite file could not be read."""


@dataclass
class RunResult:
    passed: bool
    failures: List[str] = field(default_factory=list)
    output: Optional[str] = None
    error: Optional[str] = None


@dataclass
class CaseReport:
    name: str
    repeats: int
    passes: int
    sample_failures: List[str] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return self.passes / self.repeats if self.repeats else 0.0

    @property
    def status(self) -> str:
        if self.passes == self.repeats:
            return "pass"
        return "fail" if self.passes == 0 else "flaky"


@dataclass
class Report:
    cases: List[CaseReport]
    repeats: int

    @property
    def runs(self) -> int:
        return sum(c.repeats for c in self.cases)

    @property
    def passes(self) -> int:
        return sum(c.passes for c in self.cases)

    @property
    def pass_rate(self) -> float:
        return self.passes / self.runs if self.runs else 0.0

    def count(self, status: str) -> int:
        return sum(1 for c in self.cases if c.status == status)

    def to_dict(self) -> dict:
        return {
            "repeats": self.repeats,
            "runs": self.runs,
            "passes": self.passes,
            "pass_rate": round(self.pass_rate, 4),
            "cases_pass": self.count("pass"),
            "cases_flaky": self.count("flaky"),
            "cases_fail": self.count("fail"),
            "cases": [
                {"name": c.name, "passes": c.passes, "repeats": c.repeats, "pass_rate": round(c.pass_rate, 4), "status": c.status, "sample_failures": c.sample_failures}
                for c in self.cases
            ],
        }


def _run_case_once(case: dict, generate: Generate) -> RunResult:
    prompt = case.get("prompt")
    if prompt is None:
        return RunResult(False, ["case has no 'prompt'"])
    try:
        output = generate(prompt)
    except Exception as err:  # a model/transport failure fails the run, not the process
        return RunResult(False, [f"generate error: {err}"], error=str(err))
    failures = []
    for check in case.get("checks", []):
        passed, reason = evaluate_check(output, check)
        if not passed:
            failures.append(reason)
    return RunResult(not failures, failures, output=output)


def run_suite(cases: Sequence[dict], generate: Generate, *, repeats: int = 1, concurrency: int = 1) -> Report:
    """Run every case *repeats* times through *generate* and summarize."""
    repeats = max(1, repeats)
    tasks = [index for index, _ in enumerate(cases) for _ in range(repeats)]

    def run(index: int):
        return index, _run_case_once(cases[index], generate)

    if concurrency > 1 and len(tasks) > 1:
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            outcomes = list(pool.map(run, tasks))
    else:
        outcomes = [run(index) for index in tasks]

    reports = []
    for index, case in enumerate(cases):
        runs = [result for i, result in outcomes if i == index]
        passes = sum(1 for r in runs if r.passed)
        samples: List[str] = []
        for r in runs:
            if not r.passed and r.failures and "; ".join(r.failures) not in samples:
                samples.append("; ".join(r.failures))
                if len(samples) >= 2:
                    break
        reports.append(CaseReport(name=case.get("name", f"case {index + 1}"), repeats=len(runs), passes=passes, sample_failures=samples))
    return Report(cases=reports, repeats=repeats)


def load_suite(path) -> List[dict]:
    """Load a suite: a JSON list of cases, or ``{"cases": [...]}``."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, UnicodeDecodeError) as err:
        raise SuiteError(f"cannot read suite {path}: {err}") from None
    except json.JSONDecodeError as err:
        raise SuiteError(f"suite {path} is not valid JSON: {err}") from None
    cases = data.get("cases") if isinstance(data, dict) else data
    if not isinstance(cases, list):
        raise SuiteError('suite must be a JSON list of cases, or {"cases": [...]}')
    return cases
