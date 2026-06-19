from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from time import perf_counter
from typing import Dict, Iterable, List, Tuple
import argparse
import csv
import json
from pathlib import Path
import random


@dataclass
class Edge:
    to: int
    rev: int
    capacity: int
    original: int


class Dinic:
    def __init__(self, n: int) -> None:
        self.graph: List[List[Edge]] = [[] for _ in range(n)]
        self.level = [0] * n
        self.it = [0] * n

    def add_edge(self, fr: int, to: int, capacity: int) -> int:
        forward = Edge(to=to, rev=len(self.graph[to]), capacity=capacity, original=capacity)
        backward = Edge(to=fr, rev=len(self.graph[fr]), capacity=0, original=0)
        self.graph[fr].append(forward)
        self.graph[to].append(backward)
        return len(self.graph[fr]) - 1

    def bfs(self, source: int, sink: int) -> bool:
        self.level = [-1] * len(self.graph)
        self.level[source] = 0
        q: deque[int] = deque([source])
        while q:
            v = q.popleft()
            for edge in self.graph[v]:
                if edge.capacity > 0 and self.level[edge.to] < 0:
                    self.level[edge.to] = self.level[v] + 1
                    q.append(edge.to)
        return self.level[sink] >= 0

    def dfs(self, v: int, sink: int, pushed: int) -> int:
        if v == sink:
            return pushed
        while self.it[v] < len(self.graph[v]):
            edge = self.graph[v][self.it[v]]
            if edge.capacity > 0 and self.level[v] + 1 == self.level[edge.to]:
                flow = self.dfs(edge.to, sink, min(pushed, edge.capacity))
                if flow:
                    edge.capacity -= flow
                    self.graph[edge.to][edge.rev].capacity += flow
                    return flow
            self.it[v] += 1
        return 0

    def max_flow(self, source: int, sink: int) -> int:
        flow = 0
        inf = 10**18
        while self.bfs(source, sink):
            self.it = [0] * len(self.graph)
            while True:
                pushed = self.dfs(source, sink, inf)
                if not pushed:
                    break
                flow += pushed
        return flow


class EdmondsKarp:
    def __init__(self, n: int) -> None:
        self.graph: List[List[Edge]] = [[] for _ in range(n)]

    def add_edge(self, fr: int, to: int, capacity: int) -> int:
        forward = Edge(to=to, rev=len(self.graph[to]), capacity=capacity, original=capacity)
        backward = Edge(to=fr, rev=len(self.graph[fr]), capacity=0, original=0)
        self.graph[fr].append(forward)
        self.graph[to].append(backward)
        return len(self.graph[fr]) - 1

    def max_flow(self, source: int, sink: int) -> int:
        flow = 0
        while True:
            parent: List[Tuple[int, int] | None] = [None] * len(self.graph)
            parent[source] = (-1, -1)
            q: deque[int] = deque([source])
            while q and parent[sink] is None:
                v = q.popleft()
                for i, edge in enumerate(self.graph[v]):
                    if edge.capacity > 0 and parent[edge.to] is None:
                        parent[edge.to] = (v, i)
                        q.append(edge.to)
            if parent[sink] is None:
                return flow
            pushed = 10**18
            v = sink
            while v != source:
                pv, pe = parent[v]  # type: ignore[misc]
                pushed = min(pushed, self.graph[pv][pe].capacity)
                v = pv
            v = sink
            while v != source:
                pv, pe = parent[v]  # type: ignore[misc]
                edge = self.graph[pv][pe]
                edge.capacity -= pushed
                self.graph[edge.to][edge.rev].capacity += pushed
                v = pv
            flow += pushed


@dataclass(frozen=True)
class Scenario:
    name: str
    floors: int
    apartments_per_floor: int
    isp_capacity: int
    floor_router_capacity: int
    apartment_link_capacity: int
    base_demand: int
    demand_jitter: int
    seed: int


SCENARIOS = [
    Scenario("balanced_daytime", 4, 8, 900, 260, 55, 30, 16, 3),
    Scenario("evening_streaming_surge", 4, 8, 900, 260, 55, 46, 22, 7),
    Scenario("router_bottleneck", 4, 8, 900, 145, 55, 46, 22, 11),
    Scenario("isp_upgrade", 4, 8, 1250, 260, 55, 46, 22, 7),
]


def demand_values(count: int, base: int, jitter: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    return [max(5, base + rng.randint(-jitter, jitter)) for _ in range(count)]


def build_wifi_network(scenario: Scenario, algorithm_type: type[Dinic] | type[EdmondsKarp] = Dinic):
    apartment_count = scenario.floors * scenario.apartments_per_floor
    source = 0
    gateway = 1
    first_router = 2
    first_apartment = first_router + scenario.floors
    sink = first_apartment + apartment_count
    solver = algorithm_type(sink + 1)

    solver.add_edge(source, gateway, scenario.isp_capacity)
    for floor in range(scenario.floors):
        router = first_router + floor
        solver.add_edge(gateway, router, scenario.floor_router_capacity)

    demands = demand_values(apartment_count, scenario.base_demand, scenario.demand_jitter, scenario.seed)
    apartment_edges: Dict[str, Tuple[int, int, int]] = {}
    for floor in range(scenario.floors):
        router = first_router + floor
        for unit in range(scenario.apartments_per_floor):
            apt_index = floor * scenario.apartments_per_floor + unit
            apt_node = first_apartment + apt_index
            apt_name = f"{floor + 1}{unit + 1:02d}"
            solver.add_edge(router, apt_node, scenario.apartment_link_capacity)
            edge_index = solver.add_edge(apt_node, sink, demands[apt_index])
            apartment_edges[apt_name] = (apt_node, edge_index, demands[apt_index])

    return solver, source, sink, apartment_edges, demands


def summarize_scenario(scenario: Scenario) -> dict:
    solver, source, sink, apartment_edges, demands = build_wifi_network(scenario, Dinic)
    start = perf_counter()
    satisfied = solver.max_flow(source, sink)
    runtime_ms = (perf_counter() - start) * 1000

    allocations = {}
    for apt, (node, edge_index, demand) in apartment_edges.items():
        edge = solver.graph[node][edge_index]
        allocations[apt] = demand - edge.capacity

    total_demand = sum(demands)
    underserved = sum(1 for apt, (_, _, demand) in apartment_edges.items() if allocations[apt] < demand)
    min_ratio = min(allocations[apt] / demand for apt, (_, _, demand) in apartment_edges.items())
    return {
        "scenario": scenario.name,
        "apartments": len(demands),
        "total_demand_mbps": total_demand,
        "satisfied_mbps": satisfied,
        "unmet_mbps": total_demand - satisfied,
        "satisfied_percent": round(100 * satisfied / total_demand, 1),
        "underserved_apartments": underserved,
        "minimum_apartment_satisfaction_percent": round(100 * min_ratio, 1),
        "runtime_ms": round(runtime_ms, 4),
        "allocations": allocations,
    }


def benchmark(size_values: Iterable[int]) -> List[dict]:
    rows = []
    for apartments in size_values:
        scenario = Scenario(
            name=f"{apartments}_apartments",
            floors=max(2, apartments // 16),
            apartments_per_floor=16,
            isp_capacity=apartments * 34,
            floor_router_capacity=16 * 42,
            apartment_link_capacity=70,
            base_demand=38,
            demand_jitter=24,
            seed=apartments,
        )
        for label, cls in [("Dinic", Dinic), ("Edmonds-Karp", EdmondsKarp)]:
            solver, source, sink, _, _ = build_wifi_network(scenario, cls)
            start = perf_counter()
            flow = solver.max_flow(source, sink)
            rows.append(
                {
                    "apartments": apartments,
                    "algorithm": label,
                    "max_flow_mbps": flow,
                    "runtime_ms": round((perf_counter() - start) * 1000, 4),
                }
            )
    return rows


def write_outputs(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    summaries = [summarize_scenario(s) for s in SCENARIOS]
    bench = benchmark([32, 64, 128, 256, 512])

    with (output_dir / "scenario_results.csv").open("w", newline="") as f:
        fields = [k for k in summaries[0] if k != "allocations"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in summaries:
            writer.writerow({k: row[k] for k in fields})

    with (output_dir / "benchmark_results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(bench[0]))
        writer.writeheader()
        writer.writerows(bench)

    (output_dir / "allocations.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")

    print("Scenario results")
    for row in summaries:
        bar = "#" * int(row["satisfied_percent"] // 5)
        print(
            f"{row['scenario']:<24} {row['satisfied_percent']:>5.1f}% "
            f"{bar:<20} unmet={row['unmet_mbps']} Mbps"
        )
    print(f"\nWrote results to {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Wi-Fi bandwidth allocation with Dinic's maximum flow.")
    parser.add_argument("--output-dir", default="results", help="Directory for CSV and JSON outputs.")
    args = parser.parse_args()
    write_outputs(Path(args.output_dir))


if __name__ == "__main__":
    main()
