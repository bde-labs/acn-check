Check one saved Australian Company Number with weights 8 through 1.

[![Checks](https://github.com/bde-labs/acn-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/acn-check/actions/workflows/checks.yml)

Python 3.9+ · zero dependencies · MIT

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/acn-check acn-check samples/clean.acn
pipx install git+https://github.com/bde-labs/acn-check
python3 -B -m acn_check samples/clean.acn
```

The last command prints:

```text
acn 004085616
```

## What it checks

The first eight digits use weights 8 through 1. The sum of their products is divided by 10 to find the remainder. The check digit is 10 minus the remainder; a complement of 10 is 0. Input may use nine digits or three groups of three digits separated by single spaces, followed by an optional line feed.

## Scope and non-goals

Registration status, business names, the eleven-digit modulus-89 number, and a separate registered-body or registered-scheme label are out of scope. The check runs offline on one saved file.

## Contributing

Issues, fixtures, and pull requests are welcome.
