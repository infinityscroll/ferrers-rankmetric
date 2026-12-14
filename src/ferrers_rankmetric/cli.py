"""Command-line verification of arbitrary binary Ferrers code certificates."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .certificate import analyse_certificate, load_certificate


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ferrers-check",
        description="Check a binary Ferrers rank-metric generator certificate",
    )
    parser.add_argument("certificate", help="path to a JSON generator certificate")
    parser.add_argument(
        "--distance", type=int,
        help="target distance for the Etzion--Silberstein bound (default: observed minimum)",
    )
    parser.add_argument(
        "--max-dimension", type=int, default=20,
        help="explicit exponential-work cap (default: 20)",
    )
    args = parser.parse_args(argv)
    try:
        result = analyse_certificate(
            load_certificate(args.certificate),
            distance=args.distance,
            max_dimension=args.max_dimension,
        )
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ferrers-check: {exc}\n")
    json.dump(result, sys.stdout, sort_keys=True, indent=2)
    print()
    return 0
