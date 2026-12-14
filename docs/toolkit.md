# Binary Ferrers rank-metric toolkit

This pure-Python package analyzes **F2-linear subspaces of binary matrices**
supported on any top-aligned Ferrers diagram with nonincreasing column heights.
It uses exact bit operations and has no SageMath dependency. It does **not**
yet handle general finite fields, construct optimal codes, or prove that a
larger code cannot exist outside a completed bounded exhaustive search.
The motivating research paper's upper-bound proof is separate from this package.

## Install and run

From the repository root:

```bash
python3 -m pip install -e .
ferrers-check examples/tiny_code.json --distance 1
python3 -m unittest discover -s tests -v
```

For arbitrary software use:

```python
from ferrers_rankmetric import BinaryFerrersCode, FerrersDiagram

diagram = FerrersDiagram((2, 2))
code = BinaryFerrersCode(diagram, ((1, 0), (0, 2)))
assert diagram.bound_values(2) == (2, 2)
assert code.rank_distribution() == {0: 1, 1: 2, 2: 1}
assert code.minimum_distance() == 1

# On a small diagram, try to construct a code by exhaustive search.
from ferrers_rankmetric import find_binary_code
small = FerrersDiagram((3, 3, 1, 1))
candidate = find_binary_code(small, distance=3, dimension=2)
assert candidate is not None and candidate.minimum_distance() == 3
```

The same bounded search is available as a command. A found code is emitted
as a JSON generator certificate that `ferrers-check` can verify independently:

```bash
ferrers-search --heights 3,3,1,1 --distance 3 --dimension 2 > candidate.json
ferrers-check candidate.json --distance 3
```

If a target is impossible, `ferrers-search` emits a JSON object with
`found: false`, `nonexistence_proved: true`, and `proof_method` equal to
`rank_ceiling`, `singleton_bound`, or `exhaustive_search`. That object is
**not** a generator certificate. Hitting `--max-dots` or `--max-nodes`
instead exits with code 2 and emits no JSON result. Thus a stopped search
never masquerades as a nonexistence proof. The exhaustive routine is
deliberately small-instance only; trivial rank or bound rejections do not
need to enumerate candidates.

The first integer in each generator tuple is the leftmost matrix column.
Bit zero is the **top** row, so `0b101` places ones in the top and third rows
of a height-three column. Each generator must respect its column height and
the list of generators must be linearly independent.

## JSON certificate

The CLI reads any JSON object with these three required fields:

```json
{
  "field": "F2",
  "support_column_heights": [2, 2],
  "basis_column_masks": [[1, 0], [0, 1]]
}
```

Optional `dimension`, `minimum_nonzero_rank`, and `rank_distribution` claims
are compared to independent exact enumeration and cause a nonzero exit status
if false. The CLI emits machine-readable JSON containing the observed rank
distribution, minimum distance, all Etzion--Silberstein candidate bounds,
and the gap between the code dimension and the bound. The gap is **not** a
proof of optimality or non-optimality.

Library users can call `certificate_from_code(code)` to generate the same
portable certificate. It applies the same default 20-generator enumeration
cap as `rank_distribution`.

```bash
ferrers-check certificate.json --distance 1
```

Exact codeword enumeration costs exponential time in the generator dimension.
The default limit is 20 generators; `--max-dimension` changes this limit
explicitly. The current implementation is therefore a transparent small and
medium-instance verifier, not a scalable solver for arbitrary large codes.

`find_binary_code(diagram, distance, dimension)` explores small F2-linear
generator sets. It defaults to at most 12 diagram dots and 100,000 search
nodes. A returned code is checked; `None` means a rank ceiling, the bound, or
a completed search proves no such code exists. Exceeding either search limit
raises `SearchLimitExceeded`, **not** `None`, so an incomplete search cannot
be confused with a nonexistence proof.

## Bound convention

For nonincreasing column heights `h[0], ..., h[n-1]` and target distance `d`,
candidate `j` is the number of dots left after deleting the first `j`
columns and the first `d - 1 - j` rows:

```text
nu_j = sum(max(0, h[i] - d + j + 1) for i in range(j, n))
```

The minimum of these `d` values is the Etzion--Silberstein upper bound on
the dimension of a code at rank distance at least `d`. For the small diagram
`(3, 3, 1, 1)` at distance three, the candidate vector is `(2, 2, 2)`.

## Development status

This is the first public development version of a reusable library layer extracted from
the motivating research workflow. It is not a JOSS-ready submission: broader
research use, external feedback, and sustained public iteration over time are
still needed. No adoption or older public development history is claimed.
