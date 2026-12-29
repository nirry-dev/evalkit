"""Command line: ``evalkit SUITE.json`` runs an eval suite against an endpoint.

    evalkit suite.json --url http://localhost:8080/v1/chat/completions -m llama-8b
    evalkit suite.json --repeats 5 --min-pass-rate 0.8 --json

Exit status: 0 when the overall pass-rate meets --min-pass-rate (default 1.0), 1
when it doesn't, 2 for a bad call or an unreadable suite.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.error
import urllib.request
from typing import Optional, Sequence

from . import __version__
from .runner import Report, SuiteError, load_suite, run_suite

DEFAULT_URL = "http://localhost:8080/v1/chat/completions"


def make_generate(url, model, headers, max_tokens, timeout, temperature):
    def generate(prompt: str) -> str:
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "stream": False}
        if temperature is not None:
            payload["temperature"] = temperature
        request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST", headers={**headers, "content-type": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            obj = json.loads(resp.read().decode("utf-8"))
        choices = obj.get("choices") or []
        if not choices:
            raise RuntimeError("no choices in response")
        message = choices[0].get("message") or {}
        return message.get("content") or choices[0].get("text") or ""

    return generate


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="evalkit", description="Run an eval suite against a local, OpenAI-compatible LLM endpoint.")
    p.add_argument("suite", help="a JSON suite file (a list of cases, or {\"cases\": [...]})")
    p.add_argument("--url", default=DEFAULT_URL, help=f"chat-completions URL (default: {DEFAULT_URL})")
    p.add_argument("-m", "--model", default="default", help="model name to request")
    p.add_argument("-r", "--repeats", type=int, default=1, metavar="N", help="run each case N times (default: 1)")
    p.add_argument("-c", "--concurrency", type=int, default=1, metavar="C", help="concurrent requests (default: 1)")
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--temperature", type=float, default=None, help="sampling temperature (default: the server's)")
    p.add_argument("--timeout", type=float, default=60.0, metavar="S")
    p.add_argument("--min-pass-rate", type=float, default=1.0, metavar="R", help="exit 0 only if the pass-rate is at least R (default: 1.0)")
    p.add_argument("--api-key-env", metavar="VAR", help="environment variable holding a bearer token")
    p.add_argument("--json", action="store_true", help="output JSON")
    p.add_argument("-V", "--version", action="version", version=f"evalkit {__version__}")
    return p


def _print(report: Report, suite: str, model: str) -> None:
    print(f"suite   {suite}   model {model}   repeats {report.repeats}")
    width = max((len(c.name) for c in report.cases), default=0)
    for c in report.cases:
        tail = f"   {c.sample_failures[0]}" if c.sample_failures else ""
        print(f"  {c.status.ljust(5)}  {c.name.ljust(width)}  {c.passes}/{c.repeats}{tail}")
    print(
        f"  --\n  {report.passes}/{report.runs} runs passed ({round(report.pass_rate * 100)}%)   "
        f"cases: {report.count('pass')} pass, {report.count('flaky')} flaky, {report.count('fail')} fail"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)

    if not math.isfinite(args.min_pass_rate) or not (0.0 <= args.min_pass_rate <= 1.0):
        print(f"evalkit: --min-pass-rate must be finite and between 0.0 and 1.0 (got {args.min_pass_rate})", file=sys.stderr)
        return 2

    headers = {}
    if args.api_key_env:
        key = os.environ.get(args.api_key_env)
        if not key:
            print(f"evalkit: ${args.api_key_env} is not set", file=sys.stderr)
            return 2
        headers["authorization"] = f"Bearer {key}"

    try:
        cases = load_suite(args.suite)
    except SuiteError as err:
        print(f"evalkit: {err}", file=sys.stderr)
        return 2
    if not cases:
        print("evalkit: the suite has no cases", file=sys.stderr)
        return 2

    generate = make_generate(args.url, args.model, headers, args.max_tokens, args.timeout, args.temperature)
    report = run_suite(cases, generate, repeats=args.repeats, concurrency=args.concurrency)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        _print(report, args.suite, args.model)

    return 0 if report.pass_rate >= args.min_pass_rate else 1


if __name__ == "__main__":
    raise SystemExit(main())
