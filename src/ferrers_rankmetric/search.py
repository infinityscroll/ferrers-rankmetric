"""Bounded exhaustive construction on small binary Ferrers diagrams."""

from __future__ import annotations

from .core import BinaryFerrersCode, FerrersDiagram, rank_f2


class SearchLimitExceeded(RuntimeError):
    """The exact search stopped before proving presence or absence of a code."""


def _unpack(vector: int, heights: tuple[int, ...]) -> tuple[int, ...]:
    columns: list[int] = []
    for height in heights:
        columns.append(vector & ((1 << height) - 1))
        vector >>= height
    return tuple(columns)


def find_binary_code(
    diagram: FerrersDiagram,
    distance: int,
    dimension: int,
    *,
    max_dots: int = 12,
    max_nodes: int = 100_000,
) -> BinaryFerrersCode | None:
    """Find a small F2-linear code, or prove its absence.

    This enumerates candidate generator sets and verifies every new coset.
    It is practical only on small diagrams. ``None`` means nonexistence by
    a rank ceiling, the Singleton-type bound, or completed exhaustive search.
    If a guard is hit, ``SearchLimitExceeded`` is raised instead so an
    incomplete computation cannot be mistaken for a proof.
    """

    if not isinstance(diagram, FerrersDiagram):
        raise TypeError("diagram must be a FerrersDiagram")
    if type(distance) is not int or distance < 1:
        raise ValueError("distance must be a positive integer")
    if type(dimension) is not int or dimension < 0:
        raise ValueError("dimension must be a nonnegative integer")
    if type(max_dots) is not int or max_dots < 0:
        raise ValueError("max_dots must be a nonnegative integer")
    if type(max_nodes) is not int or max_nodes < 1:
        raise ValueError("max_nodes must be a positive integer")
    if dimension == 0:
        return BinaryFerrersCode(diagram, ())
    if distance > min(diagram.rows, diagram.columns):
        return None
    if dimension > diagram.dots:
        return None
    if dimension > diagram.bound(distance):
        return None
    if diagram.dots > max_dots:
        raise SearchLimitExceeded(
            f"diagram has {diagram.dots} dots, above max_dots {max_dots}"
        )

    valid: set[int] = set()
    for vector in range(1, 1 << diagram.dots):
        if rank_f2(_unpack(vector, diagram.heights), diagram.rows) >= distance:
            valid.add(vector)
    candidates = sorted(valid)
    nodes = 0

    def search(
        start: int, basis: tuple[int, ...], span: frozenset[int]
    ) -> tuple[int, ...] | None:
        nonlocal nodes
        if len(basis) == dimension:
            return basis
        for index in range(start, len(candidates)):
            nodes += 1
            if nodes > max_nodes:
                raise SearchLimitExceeded(
                    f"search exceeded max_nodes {max_nodes} before completion"
                )
            vector = candidates[index]
            if vector in span:
                continue
            coset = {vector ^ member for member in span}
            if not coset <= valid:
                continue
            found = search(index + 1, basis + (vector,), span | coset)
            if found is not None:
                return found
        return None

    result = search(0, (), frozenset((0,)))
    if result is None:
        return None
    return BinaryFerrersCode(
        diagram, (_unpack(vector, diagram.heights) for vector in result)
    )
