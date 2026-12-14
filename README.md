# Ferrers Rank-Metric Toolkit

Exact, pure-Python tools for binary linear rank-metric codes supported on
top-aligned Ferrers diagrams. The library checks generator support and
independence, computes exact rank distributions and Singleton-type bounds,
and performs a bounded exhaustive construction search on small diagrams.
It has no runtime dependencies beyond Python 3.10.

```bash
python3 -m pip install -e .
ferrers-check examples/tiny_code.json --distance 1
ferrers-search --heights 3,3,1,1 --distance 3 --dimension 2
python3 -m unittest discover -s tests -v
```

See [the user guide](docs/toolkit.md) for the bit-packed matrix convention,
certificate format, work limits, and examples. The project is in early
development; the exhaustive search is intentionally limited to small
diagrams. A returned code is a constructive lower-bound certificate, not
an upper-bound proof for arbitrary parameters.

The motivating [Etzion--Silberstein counterexample repository](https://github.com/infinityscroll/etzion-silberstein-counterexample)
contains a separate research result and specialized upper-bound verifiers.
This package does not claim to reproduce that upper-bound proof.

The software, tests, examples, and documentation in this repository are
licensed under [Apache-2.0](LICENSE). Contributions are welcome through
issues and pull requests; see [CONTRIBUTING.md](CONTRIBUTING.md).
