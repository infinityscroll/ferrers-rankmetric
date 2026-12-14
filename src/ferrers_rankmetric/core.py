"""Reusable exact-arithmetic primitives for binary Ferrers codes."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable


def rank_f2(columns: Iterable[int], row_count: int | None = None) -> int:
    """Return the exact rank of a bit-packed binary matrix.

    Each integer is a column, with bit zero denoting the top row.  If
    ``row_count`` is supplied, all bits above that many rows are rejected.
    """

    if row_count is not None and (type(row_count) is not int or row_count < 0):
        raise ValueError("row_count must be a nonnegative integer")
    pivots: dict[int, int] = {}
    for column in columns:
        if type(column) is not int or column < 0:
            raise ValueError("columns must be nonnegative integers")
        if row_count is not None and column >= 1 << row_count:
            raise ValueError("column has a bit outside row_count")
        value = column
        while value:
            pivot = value.bit_length() - 1
            if pivot in pivots:
                value ^= pivots[pivot]
            else:
                pivots[pivot] = value
                break
    return len(pivots)


@dataclass(frozen=True)
class FerrersDiagram:
    """A top-aligned Ferrers diagram with nonincreasing column heights."""

    heights: tuple[int, ...]

    def __init__(self, heights: Iterable[int]):
        values = tuple(heights)
        if not values or any(type(h) is not int or h <= 0 for h in values):
            raise ValueError("heights must be a nonempty sequence of positive integers")
        if any(left < right for left, right in zip(values, values[1:])):
            raise ValueError("column heights must be nonincreasing")
        object.__setattr__(self, "heights", values)

    @property
    def rows(self) -> int:
        return self.heights[0]

    @property
    def columns(self) -> int:
        return len(self.heights)

    @property
    def dots(self) -> int:
        return sum(self.heights)

    def contains(self, columns: Iterable[int]) -> bool:
        """Whether a bit-packed matrix is supported on this diagram."""

        values = tuple(columns)
        return len(values) == self.columns and all(
            type(value) is int and 0 <= value < 1 << height
            for value, height in zip(values, self.heights)
        )

    def bound_values(self, distance: int) -> tuple[int, ...]:
        """Return every Etzion--Silberstein Singleton-type bound value.

        Value ``j`` deletes the first ``j`` columns and the first
        ``distance - 1 - j`` rows, as in the source paper's convention.
        """

        if type(distance) is not int or distance < 1:
            raise ValueError("distance must be a positive integer")
        return tuple(
            sum(max(0, height - distance + j + 1) for height in self.heights[j:])
            for j in range(distance)
        )

    def bound(self, distance: int) -> int:
        """Return the minimum Etzion--Silberstein bound value."""

        return min(self.bound_values(distance))


@dataclass(frozen=True)
class BinaryFerrersCode:
    """A binary linear code represented by supported generator matrices."""

    diagram: FerrersDiagram
    basis: tuple[tuple[int, ...], ...]

    def __init__(self, diagram: FerrersDiagram, basis: Iterable[Iterable[int]]):
        if not isinstance(diagram, FerrersDiagram):
            raise TypeError("diagram must be a FerrersDiagram")
        generators = tuple(tuple(row) for row in basis)
        if any(not diagram.contains(generator) for generator in generators):
            raise ValueError("each generator must be supported on the diagram")
        pivots: dict[int, int] = {}
        for generator in generators:
            value = sum(column << (j * diagram.rows) for j, column in enumerate(generator))
            while value:
                pivot = value.bit_length() - 1
                if pivot in pivots:
                    value ^= pivots[pivot]
                else:
                    pivots[pivot] = value
                    break
            if value == 0:
                raise ValueError("generators must be linearly independent")
        object.__setattr__(self, "diagram", diagram)
        object.__setattr__(self, "basis", generators)

    @property
    def dimension(self) -> int:
        return len(self.basis)

    def rank_distribution(self, *, max_dimension: int = 20) -> dict[int, int]:
        """Enumerate all codewords exactly, using Gray-code updates.

        The dimension cap prevents accidental exponential work; users may
        increase it explicitly when they have enough compute resources.
        """

        if type(max_dimension) is not int or max_dimension < 0:
            raise ValueError("max_dimension must be a nonnegative integer")
        if self.dimension > max_dimension:
            raise ValueError(
                f"dimension {self.dimension} exceeds max_dimension {max_dimension}"
            )
        word = [0] * self.diagram.columns
        distribution: Counter[int] = Counter({0: 1})
        previous_gray = 0
        for index in range(1, 1 << self.dimension):
            gray = index ^ (index >> 1)
            changed = gray ^ previous_gray
            generator = self.basis[changed.bit_length() - 1]
            for column_index, component in enumerate(generator):
                word[column_index] ^= component
            distribution[rank_f2(word, self.diagram.rows)] += 1
            previous_gray = gray
        return dict(sorted(distribution.items()))

    def minimum_distance(self, *, max_dimension: int = 20) -> int | None:
        """Minimum nonzero rank, or ``None`` for the zero-dimensional code."""

        if self.dimension == 0:
            return None
        distribution = self.rank_distribution(max_dimension=max_dimension)
        return min(rank for rank, count in distribution.items() if rank > 0 and count)
