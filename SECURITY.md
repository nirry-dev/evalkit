# Security Policy

## Reporting a vulnerability

Please report security issues privately to **info@nirry.net** rather than in a
public issue. You'll get an acknowledgement, and a fix or a clear explanation.

## Design notes

- A suite is **data**: evalkit reads prompts and check definitions from it and
  runs the checks. It does not execute code from a suite, and a regex check is
  compiled from the suite's pattern, so treat suites you didn't write as you would
  any input (a crafted pattern could be slow — keep patterns simple).
- evalkit connects only to the endpoint you point it at, and sends only the
  prompts in your suite. A model failure fails that run, not the process.
- A bearer token is read from an environment variable (`--api-key-env`), not from
  the command line.

## Supported versions

Fixes land on the latest release.
