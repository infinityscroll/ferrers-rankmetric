"""Reproducible, bounded construction search for small binary Ferrers codes."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .certificate import analyse_certificate, certificate_from_code
from .core import FerrersDiagram
from .search import SearchLimitExceeded, find_binary_code


def _heights(value: str) -> tuple[int, ...]:
    try:
        return tuple(int(item.strip()) for item in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "heights must be comma-separated positive integers"
        ) from exc


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ferrers-search",
        description="Exhaustively search a small binary Ferrers diagram for a code",
    )
    parser.add_argument("--heights", required=True, type=_heights,
                        help="nonincreasing column heights, e.g. 3,3,1,1")
    parser.add_argument("--distance", type=int, required=True)
    parser.add_argument("--dimension", type=int, required=True)
    parser.add_argument("--max-dots", type=int, default=12)
    parser.add_argument("--max-nodes", type=int, default=100_000)
    args = parser.parse_args(argv)
    try:
        diagram = FerrersDiagram(args.heights)
        code = find_binary_code(
            diagram, args.distance, args.dimension,
            max_dots=args.max_dots, max_nodes=args.max_nodes,
        )
        if code is None:
            if args.distance > min(diagram.rows, diagram.columns):
                proof_method = "rank_ceiling"
            elif args.dimension > diagram.bound(args.distance):
                proof_method = "singleton_bound"
            else:
                proof_method = "exhaustive_search"
            json.dump({
                "found": False,
                "nonexistence_proved": True,
                "proof_method": proof_method,
                "support_column_heights": list(diagram.heights),
                "target_distance": args.distance,
                "target_dimension": args.dimension,
            }, sys.stdout, sort_keys=True, indent=2)
        else:
            certificate = certificate_from_code(code)
            # Refuse to print a purported witness unless the normal checker
            # accepts it and verifies the requested distance.
            analyse_certificate(certificate, distance=args.distance)
            json.dump(certificate, sys.stdout, sort_keys=True, indent=2)
        print()
        return 0
    except (SearchLimitExceeded, ValueError, TypeError) as exc:
        parser.exit(2, f"ferrers-search: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
