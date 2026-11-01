"""evalkit — a tiny offline eval harness for local LLMs.

Write a few cases — a prompt and some checks — and evalkit runs them against a
local endpoint, scores each output (substring, regex, exact match, valid JSON,
required keys, length), and reports each case as pass / flaky / fail with the
overall pass-rate. Run each case several times to see how steady the model is.

    >>> from evalkit import run_suite
    >>> cases = [{"name": "hi", "prompt": "say hello", "checks": [{"type": "contains", "value": "hello"}]}]
    >>> run_suite(cases, generate=lambda p: "hello there").pass_rate
    1.0

Pure standard library — the scoring and the harness; it talks to your endpoint
with the standard library too.
"""

from .checks import CHECKERS, evaluate_check
from .runner import CaseReport, Report, RunResult, SuiteError, load_suite, run_suite

__version__ = "0.1.0"

__all__ = [
    "run_suite",
    "load_suite",
    "evaluate_check",
    "Report",
    "CaseReport",
    "RunResult",
    "SuiteError",
    "CHECKERS",
    "__version__",
]
