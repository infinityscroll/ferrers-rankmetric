"""Exact analysis of binary Ferrers-diagram rank-metric codes.

Columns are integers whose bit zero is the top row.  No floating-point
arithmetic or external algebra package is required.
"""

from .core import BinaryFerrersCode, FerrersDiagram, rank_f2
from .certificate import analyse_certificate, certificate_from_code, load_certificate
from .search import SearchLimitExceeded, find_binary_code

__all__ = [
    "BinaryFerrersCode",
    "FerrersDiagram",
    "SearchLimitExceeded",
    "analyse_certificate",
    "certificate_from_code",
    "find_binary_code",
    "load_certificate",
    "rank_f2",
]
