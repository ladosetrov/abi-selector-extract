# abi-selector-extract

`abi-selector-extract` reads a JSON ABI and prints function selectors, event topics, or both. It is a small stdlib-only Python tool for inspecting contracts and test fixtures.

## Quick start

```sh
python -m abiextract.cli token.abi.json --selectors
```

Sample ABI:

```json
[
  {
    "type": "function",
    "name": "transfer",
    "inputs": [
      {"name": "to", "type": "address"},
      {"name": "amount", "type": "uint256"}
    ]
  }
]
```

Output:

```text
0xa9059cbb  transfer(address,uint256)
```

## Usage

```text
python -m abiextract.cli ABI_FILE [--selectors] [--topics] [--json] [--pretty]
```

If neither `--selectors` nor `--topics` is given, both groups are printed. Passing one flag limits the output to that group.

## Flags

| Flag | Effect |
| --- | --- |
| `ABI_FILE` | Path to a JSON ABI array. Required. |
| `--selectors` | Include function selectors. |
| `--topics` | Include event topics. |
| `--json` | Print a JSON object instead of text lines. |
| `--pretty` | Indent JSON output. Only used with `--json`. |

## Output format

Text output is one item per line:

```text
DIGEST  SIGNATURE
```

`DIGEST` is a 4-byte function selector or a 32-byte event topic, prefixed with `0x`. `SIGNATURE` uses canonical ABI types, including tuple components.

JSON output groups results under `selectors` and `topics`. Each item includes `name`, `signature`, and its digest field.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Extraction succeeded. |
| `1` | The ABI file could not be read, parsed, or understood. |
| `2` | Command-line usage error from `argparse`. |

## Tests

```sh
python -m unittest discover -s tests -v
```

The tests cover Keccak-256 digests, tuple signatures, text output, JSON output, and malformed input.
