
from ..src.dinic_wifi import Dinic, EdmondsKarp, SCENARIOS, build_wifi_network, summarize_scenario


def test_dinic_matches_edmonds_karp_on_project_scenarios():
    for scenario in SCENARIOS:
        dinic, s, t, _, _ = build_wifi_network(scenario, Dinic)
        ek, s2, t2, _, _ = build_wifi_network(scenario, EdmondsKarp)
        assert (s, t) == (s2, t2)
        assert dinic.max_flow(s, t) == ek.max_flow(s2, t2)


def test_summary_conserves_bandwidth():
    for scenario in SCENARIOS:
        row = summarize_scenario(scenario)
        assert row["total_demand_mbps"] == row["satisfied_mbps"] + row["unmet_mbps"]
        assert 0 <= row["minimum_apartment_satisfaction_percent"] <= 100
