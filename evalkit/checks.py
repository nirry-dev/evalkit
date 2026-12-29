"""The scorers: ways to decide whether one output passes a check.

Each checker takes the model's output and a check definition (a small dict from
the suite) and returns ``(passed, reason)`` — the reason explaining a failure.
A case passes a repeat when all of its checks pass.
"""

from __future__ import annotations

import json
import re
from typing import Callable, Dict, Tuple

__all__ = ["evaluate_check", "CHECKERS"]

Checker = Callable[[str, dict], Tuple[bool, str]]


def _hay(output: str, check: dict) -> str:
    return output.lower() if check.get("ignore_case") else output


def _val(value: str, check: dict) -> str:
    return value.lower() if check.get("ignore_case") else value


def _contains(output: str, check: dict) -> Tuple[bool, str]:
    value = check["value"]
    return _val(value, check) in _hay(output, check), f"does not contain {value!r}"


def _not_contains(output: str, check: dict) -> Tuple[bool, str]:
    value = check["value"]
    return _val(value, check) not in _hay(output, check), f"contains {value!r}"


def _equals(output: str, check: dict) -> Tuple[bool, str]:
    value = check["value"]
    a, b = (output, value) if check.get("strip") is False else (output.strip(), value.strip())
    if check.get("ignore_case"):
        a, b = a.lower(), b.lower()
    return a == b, f"does not equal {value!r}"


def _regex(output: str, check: dict) -> Tuple[bool, str]:
    flags = re.IGNORECASE if check.get("ignore_case") else 0
    return re.search(check["pattern"], output, flags) is not None, f"no match for /{check['pattern']}/"


def _not_regex(output: str, check: dict) -> Tuple[bool, str]:
    flags = re.IGNORECASE if check.get("ignore_case") else 0
    return re.search(check["pattern"], output, flags) is None, f"matched /{check['pattern']}/"


def _json_valid(output: str, check: dict) -> Tuple[bool, str]:
    try:
        json.loads(output)
        return True, ""
    except (ValueError, TypeError):
        return False, "output is not valid JSON"


def _json_has_keys(output: str, check: dict) -> Tuple[bool, str]:
    try:
        obj = json.loads(output)
    except (ValueError, TypeError):
        return False, "output is not valid JSON"
    if not isinstance(obj, dict):
        return False, "output JSON is not an object"
    missing = [k for k in check["keys"] if k not in obj]
    return not missing, f"missing JSON keys: {missing}"


def _includes_all(output: str, check: dict) -> Tuple[bool, str]:
    hay = _hay(output, check)
    missing = [v for v in check["values"] if _val(v, check) not in hay]
    return not missing, f"missing: {missing}"


def _includes_any(output: str, check: dict) -> Tuple[bool, str]:
    hay = _hay(output, check)
    return any(_val(v, check) in hay for v in check["values"]), f"contains none of {check['values']}"


def _max_length(output: str, check: dict) -> Tuple[bool, str]:
    limit = check.get("chars", check.get("value"))
    return len(output) <= limit, f"longer than {limit} chars ({len(output)})"


def _min_length(output: str, check: dict) -> Tuple[bool, str]:
    limit = check.get("chars", check.get("value"))
    return len(output) >= limit, f"shorter than {limit} chars ({len(output)})"


CHECKERS: Dict[str, Checker] = {
    "contains": _contains,
    "not_contains": _not_contains,
    "equals": _equals,
    "regex": _regex,
    "not_regex": _not_regex,
    "json_valid": _json_valid,
    "json_has_keys": _json_has_keys,
    "includes_all": _includes_all,
    "includes_any": _includes_any,
    "max_length": _max_length,
    "min_length": _min_length,
}


def evaluate_check(output: str, check: dict) -> Tuple[bool, str]:
    """Run one check against *output*; return ``(passed, reason)``."""
    kind = check.get("type")
    checker = CHECKERS.get(kind)
    if checker is None:
        return False, f"unknown check type {kind!r}"
    try:
        return checker(output, check)
    except KeyError as err:
        return False, f"invalid check {kind!r}: missing field {err}"
    except (TypeError, ValueError, re.error) as err:
        return False, f"invalid check {kind!r}: {err}"
