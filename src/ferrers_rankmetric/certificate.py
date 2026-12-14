"""Load and independently check generator certificates in JSON form."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .core import BinaryFerrersCode, FerrersDiagram


def certificate_from_code(
    code: BinaryFerrersCode, *, max_dimension: int = 20
) -> dict[str, Any]:
    """Create a self-checking JSON-serializable certificate for a binary code.

    The complete rank distribution costs exponential time in the dimension.
    The caller must explicitly raise the default cap for larger codes.
    """

    if not isinstance(code, BinaryFerrersCode):
        raise TypeError("code must be a BinaryFerrersCode")
    distribution = code.rank_distribution(max_dimension=max_dimension)
    return {
        "field": "F2",
        "support_column_heights": list(code.diagram.heights),
        "basis_column_masks": [list(generator) for generator in code.basis],
        "dimension": code.dimension,
        "minimum_nonzero_rank": next(
            (rank for rank in distribution if rank > 0), None
        ),
        "rank_distribution": {str(rank): count for rank, count in distribution.items()},
    }


def load_certificate(path: str | Path) -> dict[str, Any]:
    """Read a JSON certificate without executing code from the input file."""

    with Path(path).open(encoding="utf-8") as stream:
        document = json.load(stream)
    if not isinstance(document, dict):
        raise ValueError("certificate must be a JSON object")
    return document


def analyse_certificate(
    certificate: Mapping[str, Any],
    *,
    distance: int | None = None,
    max_dimension: int = 20,
) -> dict[str, Any]:
    """Check a binary generator certificate and return exact code statistics.

    Required keys are ``field``, ``support_column_heights``, and
    ``basis_column_masks``.  Optional declared ``dimension``,
    ``minimum_nonzero_rank``, and ``rank_distribution`` are checked against
    freshly computed values.  This verifies the supplied *lower-bound code*;
    it does not prove that no larger code exists.
    """

    if certificate.get("field") != "F2":
        raise ValueError("only field F2 is supported")
    try:
        heights = certificate["support_column_heights"]
        basis = certificate["basis_column_masks"]
    except KeyError as exc:
        raise ValueError(f"missing certificate key: {exc.args[0]}") from exc
    if not isinstance(heights, list) or not isinstance(basis, list):
        raise ValueError("heights and basis must be JSON arrays")
    if any(not isinstance(generator, list) for generator in basis):
        raise ValueError("each generator must be a JSON array")
    diagram = FerrersDiagram(heights)
    code = BinaryFerrersCode(diagram, basis)

    declared_dimension = certificate.get("dimension")
    if "dimension" in certificate and (
        type(declared_dimension) is not int or declared_dimension != code.dimension
    ):
        raise ValueError("declared dimension does not match generator rank")

    distribution = code.rank_distribution(max_dimension=max_dimension)
    minimum_distance = next((rank for rank in distribution if rank > 0), None)
    declared_distance = certificate.get("minimum_nonzero_rank")
    if "minimum_nonzero_rank" in certificate and (
        (declared_distance is not None and type(declared_distance) is not int)
        or declared_distance != minimum_distance
    ):
        raise ValueError("declared minimum_nonzero_rank does not match enumeration")

    declared_distribution = certificate.get("rank_distribution")
    if "rank_distribution" in certificate:
        if not isinstance(declared_distribution, dict):
            raise ValueError("rank_distribution must be a JSON object")
        expected: dict[int, int] = {}
        for key, count in declared_distribution.items():
            try:
                rank = int(key)
            except (ValueError, TypeError) as exc:
                raise ValueError("rank_distribution keys must be integer ranks") from exc
            if str(rank) != str(key) or type(count) is not int or count < 0:
                raise ValueError("rank_distribution must contain nonnegative integer counts")
            expected[rank] = count
        if expected != distribution:
            raise ValueError("declared rank_distribution does not match enumeration")

    target_distance = distance if distance is not None else minimum_distance
    if target_distance is not None and (
        type(target_distance) is not int or target_distance < 1
    ):
        raise ValueError("distance must be a positive integer")
    if (
        target_distance is not None
        and minimum_distance is not None
        and target_distance > minimum_distance
    ):
        raise ValueError("code does not attain the requested target distance")

    result: dict[str, Any] = {
        "field": "F2",
        "support_column_heights": list(diagram.heights),
        "dimension": code.dimension,
        "codewords": 1 << code.dimension,
        "minimum_nonzero_rank": minimum_distance,
        "rank_distribution": distribution,
        "certificate_checked": True,
    }
    if target_distance is not None:
        values = diagram.bound_values(target_distance)
        result.update({
            "target_distance": target_distance,
            "etzion_silberstein_values": list(values),
            "etzion_silberstein_bound": min(values),
            "dimension_gap_to_bound": min(values) - code.dimension,
        })
    return result
