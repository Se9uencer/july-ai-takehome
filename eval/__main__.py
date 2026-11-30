"""CLI: python -m eval compare --current runs/a --candidate runs/b --labels labels"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from eval.errors import EvalError
from eval.metrics import compare_metrics, format_metrics_report, write_json_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare critique prompt runs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    compare = sub.add_parser("compare", help="Print per-run metrics and SWITCH/KEEP.")
    compare.add_argument("--current", type=Path, required=True)
    compare.add_argument("--candidate", type=Path, required=True)
    compare.add_argument("--labels", type=Path, required=True)
    compare.add_argument(
        "--json",
        type=Path,
        metavar="PATH",
        help="Write full metrics + decision JSON to PATH.",
    )

    args = parser.parse_args(argv)
    if args.cmd == "compare":
        try:
            result = compare_metrics(args.current, args.candidate, args.labels)
        except EvalError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(format_metrics_report(result))
        if args.json is not None:
            write_json_report(result, args.json)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
