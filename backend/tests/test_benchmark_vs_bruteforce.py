"""The exact DP used as optimum reference must agree with exhaustive search."""

from pathlib import Path

import pytest

from tools.benchmark_core import TSPBenchmark
from tools.benchmark_vs_bruteforce import brute_force, exact_dp

XML_DIR = Path(__file__).resolve().parents[2] / "fichiersXMLPickupDelivery"


@pytest.mark.parametrize(
    "map_file, request_file",
    [("petitPlan.xml", "demandePetit2.xml"), ("moyenPlan.xml", "demandeMoyen3.xml")],
)
def test_exact_dp_matches_brute_force(map_file, request_file):
    bench = TSPBenchmark(XML_DIR)
    G, pairs = bench.load_map_and_requests(str(XML_DIR / map_file), str(XML_DIR / request_file))
    optimum, _t_matrix, _t_enum = brute_force(G, pairs)
    assert exact_dp(G, pairs) == pytest.approx(optimum)
