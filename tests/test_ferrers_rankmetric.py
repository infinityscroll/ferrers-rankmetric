"""Small-instance, certificate, and command-line regression tests."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from ferrers_rankmetric import (
    BinaryFerrersCode,
    FerrersDiagram,
    SearchLimitExceeded,
    analyse_certificate,
    certificate_from_code,
    find_binary_code,
    load_certificate,
    rank_f2,
)
from ferrers_rankmetric.cli import main
from ferrers_rankmetric.search_cli import main as search_main


ROOT = Path(__file__).resolve().parents[1]


class FerrersDiagramTests(unittest.TestCase):
    def test_bound_vectors_for_published_family(self) -> None:
        for heights, expected in (
            ((3, 3, 1, 1), (2, 2, 2)),
            ((4, 4, 4, 1, 1), (6, 6, 6)),
            ((5, 5, 5, 5, 1, 1), (12, 12, 12)),
        ):
            with self.subTest(heights=heights):
                diagram = FerrersDiagram(heights)
                self.assertEqual(diagram.bound_values(3), expected)
                self.assertEqual(diagram.bound(3), min(expected))

    def test_distance_edges(self) -> None:
        diagram = FerrersDiagram((2, 2))
        self.assertEqual(diagram.bound_values(1), (4,))
        self.assertEqual(diagram.bound_values(2), (2, 2))
        self.assertEqual(diagram.bound_values(3), (0, 1, 0))
        with self.assertRaises(ValueError):
            diagram.bound(0)

    def test_invalid_diagrams_and_masks(self) -> None:
        for heights in ((), (2, 3), (2, 0), (2, True)):
            with self.subTest(heights=heights), self.assertRaises(ValueError):
                FerrersDiagram(heights)
        diagram = FerrersDiagram((2, 1))
        self.assertTrue(diagram.contains((3, 1)))
        for matrix in ((4, 0), (0, 2), (0,), (True, 0)):
            with self.subTest(matrix=matrix):
                self.assertFalse(diagram.contains(matrix))


class CodeTests(unittest.TestCase):
    def test_rank_and_distribution(self) -> None:
        diagram = FerrersDiagram((2, 2))
        code = BinaryFerrersCode(diagram, ((1, 0), (0, 2)))
        self.assertEqual(rank_f2((1, 2), 2), 2)
        self.assertEqual(rank_f2((1, 1), 2), 1)
        self.assertEqual(code.rank_distribution(), {0: 1, 1: 2, 2: 1})
        self.assertEqual(code.minimum_distance(), 1)
        with self.assertRaisesRegex(ValueError, "max_dimension"):
            code.rank_distribution(max_dimension=1)

    def test_zero_code_and_dependent_generators(self) -> None:
        diagram = FerrersDiagram((2, 1))
        zero = BinaryFerrersCode(diagram, ())
        self.assertEqual(zero.rank_distribution(), {0: 1})
        self.assertIsNone(zero.minimum_distance())
        with self.assertRaisesRegex(ValueError, "linearly independent"):
            BinaryFerrersCode(diagram, ((1, 0), (1, 0)))
        with self.assertRaisesRegex(ValueError, "supported"):
            BinaryFerrersCode(diagram, ((0, 2),))
        with self.assertRaises(ValueError):
            rank_f2((4,), 2)

    def test_gray_enumerator_agrees_with_direct_enumerator(self) -> None:
        diagram = FerrersDiagram((3, 3, 1))
        basis = ((1, 0, 0), (0, 2, 0), (4, 1, 1))
        code = BinaryFerrersCode(diagram, basis)
        direct: dict[int, int] = {}
        for coefficients in range(1 << len(basis)):
            word = [0] * diagram.columns
            for bit, generator in enumerate(basis):
                if coefficients & (1 << bit):
                    for j, component in enumerate(generator):
                        word[j] ^= component
            rank = rank_f2(word, diagram.rows)
            direct[rank] = direct.get(rank, 0) + 1
        self.assertEqual(code.rank_distribution(), direct)

    def test_bounded_exhaustive_search(self) -> None:
        diagram = FerrersDiagram((3, 3, 1, 1))
        code = find_binary_code(diagram, 3, 2, max_nodes=100_000)
        self.assertIsNotNone(code)
        assert code is not None
        self.assertEqual(code.dimension, 2)
        self.assertEqual(code.minimum_distance(), 3)
        self.assertIsNone(find_binary_code(FerrersDiagram((1, 1)), 2, 1))
        self.assertIsNone(find_binary_code(FerrersDiagram((1,)), 10**9, 1))
        with self.assertRaises(SearchLimitExceeded):
            find_binary_code(diagram, 3, 2, max_dots=7)
        with self.assertRaises(SearchLimitExceeded):
            find_binary_code(diagram, 3, 2, max_nodes=1)


class CertificateTests(unittest.TestCase):
    def test_exported_certificate_round_trip(self) -> None:
        code = BinaryFerrersCode(FerrersDiagram((2, 2)), ((1, 0), (0, 2)))
        certificate = certificate_from_code(code)
        self.assertEqual(certificate["basis_column_masks"], [[1, 0], [0, 2]])
        self.assertEqual(certificate["rank_distribution"], {"0": 1, "1": 2, "2": 1})
        self.assertEqual(analyse_certificate(certificate)["rank_distribution"],
                         {0: 1, 1: 2, 2: 1})
        with self.assertRaisesRegex(ValueError, "max_dimension"):
            certificate_from_code(code, max_dimension=1)

    def test_example_certificate(self) -> None:
        result = analyse_certificate(load_certificate(ROOT / "examples/tiny_code.json"))
        self.assertEqual(result["dimension"], 2)
        self.assertEqual(result["minimum_nonzero_rank"], 1)
        self.assertEqual(result["rank_distribution"], {0: 1, 1: 2, 2: 1})
        self.assertEqual(result["etzion_silberstein_values"], [4])

    def test_tampered_metadata_rejected(self) -> None:
        source = load_certificate(ROOT / "examples/tiny_code.json")
        for change in (
            {"field": "F3"},
            {"dimension": 3},
            {"dimension": None},
            {"minimum_nonzero_rank": 2},
            {"minimum_nonzero_rank": None},
            {"rank_distribution": {"0": 1}},
            {"rank_distribution": None},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                analyse_certificate({**source, **change})

    def test_zero_code_may_declare_null_minimum_rank(self) -> None:
        certificate = certificate_from_code(BinaryFerrersCode(FerrersDiagram((1,)), ()))
        self.assertIsNone(certificate["minimum_nonzero_rank"])
        self.assertIsNone(analyse_certificate(certificate)["minimum_nonzero_rank"])

    def test_target_distance_must_be_attained(self) -> None:
        source = load_certificate(ROOT / "examples/tiny_code.json")
        with self.assertRaisesRegex(ValueError, "target distance"):
            analyse_certificate(source, distance=2)

    def test_cli_json(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main([
                str(ROOT / "examples/tiny_code.json"),
                "--distance", "1",
            ]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["dimension"], 2)
        self.assertEqual(report["etzion_silberstein_values"], [4])

    def test_search_cli_witness_and_proved_absence(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(search_main([
                "--heights", "3,3,1,1", "--distance", "3", "--dimension", "2",
            ]), 0)
        certificate = json.loads(output.getvalue())
        self.assertEqual(analyse_certificate(certificate, distance=3)["dimension"], 2)

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(search_main([
                "--heights", "1,1", "--distance", "2", "--dimension", "1",
            ]), 0)
        absent = json.loads(output.getvalue())
        self.assertEqual(absent["found"], False)
        self.assertEqual(absent["nonexistence_proved"], True)
        self.assertEqual(absent["proof_method"], "rank_ceiling")

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(search_main([
                "--heights", "2,2", "--distance", "2", "--dimension", "3",
            ]), 0)
        self.assertEqual(json.loads(output.getvalue())["proof_method"],
                         "singleton_bound")

    def test_search_cli_limit_never_reports_absence(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            search_main([
                "--heights", "3,3,1,1", "--distance", "3", "--dimension", "2",
                "--max-nodes", "1",
            ])
        self.assertEqual(stopped.exception.code, 2)
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
