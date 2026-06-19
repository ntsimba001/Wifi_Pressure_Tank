# Wi-Fi Bandwidth Allocation with Dinic's Algorithm

This final project applies Dinic's maximum-flow algorithm to a residential Wi-Fi bandwidth allocation problem. The building network is modeled as a flow graph:

- source -> internet gateway capacity
- gateway -> floor routers
- floor routers -> apartment links
- apartments -> sink, where each apartment edge represents demand

The maximum flow is the largest amount of demand that can be satisfied without violating ISP, router, or apartment-link capacity constraints.

## Files

- `src/dinic_wifi.py` - Dinic implementation, comparison Edmonds-Karp implementation, scenario generator, and experiment runner.
- `tests/test_dinic_wifi.py` - correctness checks comparing Dinic against Edmonds-Karp on the project scenarios.
- `results/scenario_results.csv` - generated final experiment results.
- `results/benchmark_results.csv` - generated runtime comparison data.
- `results/allocations.json` - generated per-apartment allocation details.
- `final_report_dinic_wifi.pdf` - 3-5 page final report.
- `final_slides_dinic_wifi.pptx` - final presentation slides.

## Run The Demo

```bash
python3 src/dinic_wifi.py --output-dir results
```

Expected output is a short text summary showing how much apartment demand each scenario satisfies, plus CSV and JSON files in `results/`.

## Run The GUI

```bash
python3 src/gui.py
```

The GUI lets you choose a scenario, adjust capacities and demand, run Dinic's algorithm, and inspect per-apartment bandwidth allocation.

## Run Tests

```bash
python3 -m pytest tests
```

If `pytest` is not installed, the project code can still be run directly with the demo command above.

## Experiment Scenarios

The final results compare four deterministic scenarios:

- `balanced_daytime` - normal traffic where the network has enough spare capacity.
- `evening_streaming_surge` - higher apartment demand during peak usage.
- `router_bottleneck` - the same surge with weaker floor-router capacity.
- `isp_upgrade` - the evening surge after increasing ISP capacity.

The benchmark also compares Dinic with Edmonds-Karp as the number of apartments increases.
