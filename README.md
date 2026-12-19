A 10-digit National Provider Identifier still needs the CMS constant 24, because ordinary Luhn rejects the published example.

[![Checks](https://github.com/bde-labs/npi-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/npi-check/actions/workflows/checks.yml) ![Python 3.9 or newer](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-green)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/npi-check npi-check samples/clean.txt
pipx install git+https://github.com/bde-labs/npi-check
python3 -B -m npi_check samples/clean.txt
```

The clean sample prints `npi 1234567893`. The failing sample prints `error bad-check`.

## What it checks

The check doubles alternate digits among the first nine, starting at the right. It adds the digits of each product and the constant 24, then compares the resulting check digit with the tenth digit.

## Scope and non-goals

The 15-digit card form is rejected as the wrong length. The command does not contact a registry. A first digit other than 1 or 2 is not a failure.

## Contributing

Issues, fixtures, and pull requests are welcome.
