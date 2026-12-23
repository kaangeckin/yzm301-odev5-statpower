"""Thin CLI layer implementing the `gpower-clone` contract.

Output is always a single-line JSON object. On any error, prints
{"error":"<message>"} and exits with a non-zero exit code.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import NoReturn, Sequence

from .engine import PowerAnalysisError, calculate


class _JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that emits contract-compliant JSON errors instead of usage text."""

    def error(self, message: str) -> NoReturn:
        print(json.dumps({"error": message}, ensure_ascii=False, separators=(",", ":")))
        sys.exit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = _JsonArgumentParser(
        prog="gpower-clone",
        description="Clean-room statistical power analysis CLI (t2-indep).",
    )
    parser.add_argument("--test", required=True, help="Test family (e.g., t2-indep)")
    parser.add_argument("--mode", required=True, help="Analysis mode: a-priori or post-hoc")
    parser.add_argument("--tails", type=int, default=2, help="Number of tails: 1 or 2")
    parser.add_argument("--d", type=float, required=True, help="Cohen's d effect size (> 0)")
    parser.add_argument("--alpha", type=float, required=True, help="Type I error probability (0, 1)")
    parser.add_argument("--power", type=float, default=None, help="Target power (0, 1) for a-priori")
    parser.add_argument("--ratio", type=float, default=1.0, help="Allocation ratio N2/N1 (> 0)")
    parser.add_argument("--n1", type=int, default=None, help="Group 1 sample size for post-hoc")
    parser.add_argument("--n2", type=int, default=None, help="Group 2 sample size for post-hoc")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = calculate(
            test=args.test,
            mode=args.mode,
            tails=args.tails,
            d=args.d,
            alpha=args.alpha,
            power=args.power,
            ratio=args.ratio,
            n1=args.n1,
            n2=args.n2,
        )
    except PowerAnalysisError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, separators=(",", ":")))
        return 1
    except Exception as exc:  # pragma: no cover - defensive fallback
        print(json.dumps({"error": f"unexpected error: {exc}"}, ensure_ascii=False, separators=(",", ":")))
        return 1

    print(json.dumps(result.to_dict(), ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
