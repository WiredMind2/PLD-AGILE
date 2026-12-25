"""Compare the shipped TSP solver with an exhaustive (brute-force) search.

For every map + request pair of ``fichiersXMLPickupDelivery`` small enough for
brute force (at most 10 nodes) this prints, per scenario:

* the gap of the heuristic's real (directed, expanded) route to the optimum,
  over ``--repeats`` runs (the solver uses simulated annealing, so it is not
  deterministic);
* the heuristic's wall time (shortest paths + solve + route expansion);
* the brute-force wall time, with and without its own shortest-path matrix;
* the speedup computed from both brute-force timings.

Usage (from ``backend/``)::

    python -m tools.benchmark_vs_bruteforce --repeats 10
"""

from __future__ import annotations

import argparse
import statistics
import time
from pathlib import Path

import networkx as nx

from .benchmark_core import TSPBenchmark
from .path_utils import tour_cost
from .tsp_core import generate_all_valid_tours

MAX_BRUTE_FORCE_NODES = 10
MAX_DP_NODES = 18
DEFAULT_XML_DIR = Path(__file__).resolve().parents[2] / "fichiersXMLPickupDelivery"


def brute_force(G: nx.DiGraph, pairs: list[tuple[str, str]]) -> tuple[float, float, float]:
    """Return (optimal directed cost, matrix seconds, enumeration seconds)."""
    nodes: list[str] = []
    for pickup, delivery in pairs:
        for node in (pickup, delivery):
            if node not in nodes:
                nodes.append(node)

    t0 = time.perf_counter()
    sp_graph: dict = {u: {} for u in nodes}
    for u in nodes:
        for v in nodes:
            if u != v:
                try:
                    cost = nx.shortest_path_length(G, u, v, weight="weight")
                except nx.NetworkXNoPath:
                    cost = float("inf")
                sp_graph[u][v] = {"cost": cost, "path": []}
    t_matrix = time.perf_counter() - t0

    t0 = time.perf_counter()
    best = min(tour_cost(t, sp_graph) for t in generate_all_valid_tours(pairs, start_node=None))
    t_enum = time.perf_counter() - t0
    return best, t_matrix, t_enum


def exact_dp(G: nx.DiGraph, pairs: list[tuple[str, str]]) -> float:
    """Optimal directed cost by Held-Karp over subsets, with precedence.

    Same problem as ``brute_force`` (closed tour, each pickup before its
    delivery in the visiting order) solved exactly for larger instances, where
    enumerating permutations is infeasible. Used as the optimum reference when
    there are more than ``MAX_BRUTE_FORCE_NODES`` nodes.
    """
    pickups = [p for p, _ in pairs]
    nodes = [n for pair in pairs for n in pair]
    index = {n: i for i, n in enumerate(nodes)}
    n = len(nodes)
    need = [0] * n  # bitmask that must already be visited before node i
    for p, d in pairs:
        need[index[d]] = 1 << index[p]
    dist = [[0.0] * n for _ in range(n)]
    for u in nodes:
        lengths = nx.single_source_dijkstra_path_length(G, u, weight="weight")
        for v in nodes:
            dist[index[u]][index[v]] = lengths.get(v, float("inf"))

    best = float("inf")
    for s in (index[p] for p in pickups):
        layer = {(1 << s, s): 0.0}
        for _ in range(n - 1):
            nxt: dict[tuple[int, int], float] = {}
            for (mask, last), cost in layer.items():
                for v in range(n):
                    bit = 1 << v
                    if mask & bit or (need[v] & ~mask):
                        continue
                    key = (mask | bit, v)
                    c = cost + dist[last][v]
                    if c < nxt.get(key, float("inf")):
                        nxt[key] = c
            layer = nxt
        for (_mask, last), cost in layer.items():
            best = min(best, cost + dist[last][s])
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--xml-dir", type=Path, default=DEFAULT_XML_DIR)
    parser.add_argument("--repeats", type=int, default=10, help="heuristic runs per scenario")
    args = parser.parse_args()

    bench = TSPBenchmark(args.xml_dir)
    gaps_all: list[float] = []
    speedups_all: list[float] = []
    print("scenario | nodes | gap% min/median/max | heuristic s (median) | brute s enum-only / with matrix | speedup enum-only / with matrix")
    for map_path, req_path in bench.find_test_combinations():
        G, pairs = bench.load_map_and_requests(map_path, req_path)
        nodes = len(pairs) * 2
        depot = pairs[0][0]
        if nodes > MAX_BRUTE_FORCE_NODES:
            if nodes > MAX_DP_NODES:
                print(f"{Path(req_path).stem} | {nodes} | skipped (too large)")
                continue
            t0 = time.perf_counter()
            optimum = exact_dp(G, pairs)
            t_dp = time.perf_counter() - t0
            gaps = []
            for _ in range(args.repeats):
                _t, _c, _n, expanded = bench.run_tsp_heuristic(G, pairs, depot)
                gaps.append((expanded - optimum) / optimum * 100)
            gaps_all += gaps
            print(
                f"{Path(req_path).stem} | {nodes} | {min(gaps):.2f} / {statistics.median(gaps):.2f} / {max(gaps):.2f}"
                f" | (optimum from exact DP in {t_dp:.1f}s; no brute-force timing)"
            )
            continue
        optimum, t_matrix, t_enum = brute_force(G, pairs)
        dp_check = exact_dp(G, pairs)
        assert abs(dp_check - optimum) < 1e-6, (dp_check, optimum)
        gaps, times = [], []
        for _ in range(args.repeats):
            elapsed, _compact, _n, expanded = bench.run_tsp_heuristic(G, pairs, depot)
            gaps.append((expanded - optimum) / optimum * 100)
            times.append(elapsed)
        t_h = statistics.median(times)
        s_enum = t_enum / t_h if t_h > 0 else float("nan")
        s_full = (t_matrix + t_enum) / t_h if t_h > 0 else float("nan")
        gaps_all += gaps
        if t_h > 0:
            speedups_all.append(s_full)
        print(
            f"{Path(req_path).stem} | {nodes} | {min(gaps):.2f} / {statistics.median(gaps):.2f} / {max(gaps):.2f}"
            f" | {t_h:.4f} | {t_enum:.4f} / {t_matrix + t_enum:.4f} | {s_enum:.2f}x / {s_full:.2f}x"
        )
    if gaps_all:
        print(f"OVERALL gap% (all scenarios, vs optimum) min {min(gaps_all):.2f} max {max(gaps_all):.2f}")
    if speedups_all:
        print(f"OVERALL speedup (with matrix) min {min(speedups_all):.2f}x max {max(speedups_all):.2f}x")


if __name__ == "__main__":
    main()
