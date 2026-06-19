from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from time import perf_counter
from typing import Any

try:
    from dinic_wifi import Dinic, SCENARIOS, Scenario, build_wifi_network
except ImportError:
    from .dinic_wifi import Dinic, SCENARIOS, Scenario, build_wifi_network


BG = "#F7F4EF"
INK = "#17212B"
BLUE = "#133B5C"
TEAL = "#2A9D8F"
RUST = "#A6422B"
GOLD = "#E9C46A"
MUTED = "#5C6670"
LINE = "#D8D0C5"
WHITE = "#FFFFFF"


def display_name(name: str) -> str:
    return name.replace("_", " ").title()


class WifiFlowApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Dinic Wi-Fi Bandwidth Allocation")
        self.geometry("1120x760")
        self.minsize(980, 680)
        self.configure(bg=BG)
        self.scenario_lookup = {display_name(s.name): s for s in SCENARIOS}
        self.current_result: dict[str, Any] | None = None

        self._configure_styles()
        self._build_layout()
        self._load_scenario(SCENARIOS[0])
        self.run_scenario()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=WHITE, bordercolor=LINE, relief="solid")
        style.configure("TLabel", background=BG, foreground=INK, font=("Aptos", 11))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Aptos", 10))
        style.configure("Title.TLabel", background=BG, foreground=INK, font=("Aptos Display", 26, "bold"))
        style.configure("Kicker.TLabel", background=BG, foreground=RUST, font=("Aptos", 10, "bold"))
        style.configure("Metric.TLabel", background=WHITE, foreground=BLUE, font=("Aptos Display", 24, "bold"))
        style.configure("MetricLabel.TLabel", background=WHITE, foreground=MUTED, font=("Aptos", 10))
        style.configure("TButton", background=BLUE, foreground=WHITE, font=("Aptos", 11, "bold"), padding=(14, 8))
        style.map("TButton", background=[("active", "#0F2E47")])
        style.configure("TCombobox", fieldbackground=WHITE, background=WHITE, padding=5)
        style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=28, font=("Aptos", 10))
        style.configure("Treeview.Heading", background=BLUE, foreground=WHITE, font=("Aptos", 10, "bold"))

    def _build_layout(self) -> None:
        root = ttk.Frame(self, padding=24)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text="FINAL PROJECT GUI", style="Kicker.TLabel").pack(anchor="w")
        ttk.Label(root, text="Wi-Fi Bandwidth Allocation", style="Title.TLabel").pack(anchor="w", pady=(4, 2))
        ttk.Label(
            root,
            text="Run Dinic's maximum-flow algorithm on building network scenarios.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 18))

        top = ttk.Frame(root)
        top.pack(fill="x", pady=(0, 16))

        controls = ttk.Frame(top, style="Panel.TFrame", padding=18)
        controls.pack(side="left", fill="y")
        ttk.Label(controls, text="Scenario").grid(row=0, column=0, sticky="w")
        self.scenario_var = tk.StringVar(value=display_name(SCENARIOS[0].name))
        combo = ttk.Combobox(
            controls,
            textvariable=self.scenario_var,
            values=list(self.scenario_lookup),
            state="readonly",
            width=28,
        )
        combo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 14))
        combo.bind("<<ComboboxSelected>>", self._on_scenario_selected)

        self.vars: dict[str, tk.IntVar] = {
            "isp_capacity": tk.IntVar(),
            "floor_router_capacity": tk.IntVar(),
            "apartment_link_capacity": tk.IntVar(),
            "base_demand": tk.IntVar(),
            "demand_jitter": tk.IntVar(),
        }
        labels = {
            "isp_capacity": "ISP capacity",
            "floor_router_capacity": "Floor router cap",
            "apartment_link_capacity": "Apartment link cap",
            "base_demand": "Base demand",
            "demand_jitter": "Demand jitter",
        }
        limits = {
            "isp_capacity": (300, 1600),
            "floor_router_capacity": (80, 420),
            "apartment_link_capacity": (20, 120),
            "base_demand": (10, 80),
            "demand_jitter": (0, 40),
        }
        for i, key in enumerate(self.vars, start=2):
            ttk.Label(controls, text=f"{labels[key]} (Mbps)").grid(row=i, column=0, sticky="w", pady=4)
            spin = ttk.Spinbox(
                controls,
                from_=limits[key][0],
                to=limits[key][1],
                textvariable=self.vars[key],
                width=8,
                command=self._mark_custom,
            )
            spin.grid(row=i, column=1, sticky="e", padx=(12, 0), pady=4)
            spin.bind("<KeyRelease>", lambda _event: self._mark_custom())

        ttk.Button(controls, text="Run Max Flow", command=self.run_scenario).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(16, 0)
        )
        controls.columnconfigure(0, weight=1)

        metrics = ttk.Frame(top)
        metrics.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.metric_labels: dict[str, tuple[ttk.Label, ttk.Label]] = {}
        for i, key in enumerate(["satisfied", "unmet", "rate", "underserved"]):
            card = ttk.Frame(metrics, style="Panel.TFrame", padding=18)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=8, pady=8)
            value = ttk.Label(card, text="--", style="Metric.TLabel")
            label = ttk.Label(card, text=key, style="MetricLabel.TLabel")
            value.pack(anchor="w")
            label.pack(anchor="w", pady=(4, 0))
            self.metric_labels[key] = (value, label)
        for i in range(2):
            metrics.columnconfigure(i, weight=1)
            metrics.rowconfigure(i, weight=1)

        middle = ttk.Frame(root)
        middle.pack(fill="both", expand=True)

        left = ttk.Frame(middle, style="Panel.TFrame", padding=18)
        left.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="Allocation by Apartment", background=WHITE, foreground=INK, font=("Aptos", 14, "bold")).pack(anchor="w")
        self.tree = ttk.Treeview(left, columns=("apt", "demand", "allocated", "unmet", "rate"), show="headings")
        headings = {
            "apt": "Apartment",
            "demand": "Demand",
            "allocated": "Allocated",
            "unmet": "Unmet",
            "rate": "Satisfied",
        }
        widths = {"apt": 95, "demand": 95, "allocated": 95, "unmet": 95, "rate": 95}
        for key, label in headings.items():
            self.tree.heading(key, text=label)
            self.tree.column(key, width=widths[key], anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(12, 0))

        right = ttk.Frame(middle, style="Panel.TFrame", padding=18)
        right.pack(side="left", fill="both", padx=(16, 0))
        ttk.Label(right, text="Capacity View", background=WHITE, foreground=INK, font=("Aptos", 14, "bold")).pack(anchor="w")
        self.canvas = tk.Canvas(right, width=360, height=390, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=(12, 0))

    def _on_scenario_selected(self, _event: tk.Event) -> None:
        self._load_scenario(self.scenario_lookup[self.scenario_var.get()])

    def _mark_custom(self) -> None:
        if not self.scenario_var.get().endswith("(Custom)"):
            self.scenario_var.set(f"{self.scenario_var.get()} (Custom)")

    def _load_scenario(self, scenario: Scenario) -> None:
        for key, var in self.vars.items():
            var.set(getattr(scenario, key))

    def _selected_scenario(self) -> Scenario:
        selected = self.scenario_var.get().replace(" (Custom)", "")
        base = self.scenario_lookup.get(selected, SCENARIOS[0])
        return Scenario(
            name=base.name if selected in self.scenario_lookup else "custom",
            floors=base.floors,
            apartments_per_floor=base.apartments_per_floor,
            isp_capacity=self.vars["isp_capacity"].get(),
            floor_router_capacity=self.vars["floor_router_capacity"].get(),
            apartment_link_capacity=self.vars["apartment_link_capacity"].get(),
            base_demand=self.vars["base_demand"].get(),
            demand_jitter=self.vars["demand_jitter"].get(),
            seed=base.seed,
        )

    def run_scenario(self) -> None:
        scenario = self._selected_scenario()
        solver, source, sink, apartment_edges, demands = build_wifi_network(scenario, Dinic)
        start = perf_counter()
        satisfied = solver.max_flow(source, sink)
        runtime_ms = (perf_counter() - start) * 1000
        total_demand = sum(demands)
        unmet = total_demand - satisfied
        rate = 100 * satisfied / total_demand if total_demand else 0

        rows = []
        for apt, (node, edge_index, demand) in sorted(apartment_edges.items()):
            allocated = demand - solver.graph[node][edge_index].capacity
            apt_rate = 100 * allocated / demand if demand else 0
            rows.append((apt, demand, allocated, demand - allocated, apt_rate))

        underserved = sum(1 for row in rows if row[3] > 0)
        self.current_result = {
            "scenario": scenario,
            "total_demand": total_demand,
            "satisfied": satisfied,
            "unmet": unmet,
            "rate": rate,
            "underserved": underserved,
            "runtime_ms": runtime_ms,
            "rows": rows,
        }
        self._render_metrics()
        self._render_table()
        self._render_canvas()

    def _render_metrics(self) -> None:
        assert self.current_result is not None
        metrics = {
            "satisfied": (f"{self.current_result['satisfied']} Mbps", "satisfied demand"),
            "unmet": (f"{self.current_result['unmet']} Mbps", "unmet demand"),
            "rate": (f"{self.current_result['rate']:.1f}%", "overall satisfaction"),
            "underserved": (str(self.current_result["underserved"]), "underserved apartments"),
        }
        for key, (value, label) in metrics.items():
            value_label, text_label = self.metric_labels[key]
            value_label.configure(text=value, foreground=RUST if key in {"unmet", "underserved"} else BLUE)
            text_label.configure(text=label)

    def _render_table(self) -> None:
        assert self.current_result is not None
        self.tree.delete(*self.tree.get_children())
        for apt, demand, allocated, unmet, rate in self.current_result["rows"]:
            tag = "unmet" if unmet else "ok"
            self.tree.insert("", "end", values=(apt, demand, allocated, unmet, f"{rate:.1f}%"), tags=(tag,))
        self.tree.tag_configure("unmet", background="#F8E6DF")
        self.tree.tag_configure("ok", background="#EEF7F4")

    def _render_canvas(self) -> None:
        assert self.current_result is not None
        scenario: Scenario = self.current_result["scenario"]
        self.canvas.delete("all")

        def text(x: int, y: int, value: str, size: int = 11, color: str = INK, anchor: str = "w", bold: bool = False) -> None:
            font = ("Aptos", size, "bold" if bold else "normal")
            self.canvas.create_text(x, y, text=value, fill=color, font=font, anchor=anchor)

        def bar(y: int, label: str, value: float, maximum: float, color: str) -> None:
            text(24, y, label, 10, MUTED)
            self.canvas.create_rectangle(24, y + 18, 324, y + 34, fill="#ECE8E1", width=0)
            width = 300 * min(value / maximum, 1) if maximum else 0
            self.canvas.create_rectangle(24, y + 18, 24 + width, y + 34, fill=color, width=0)
            text(330, y + 26, f"{value:.0f}", 10, INK, anchor="w", bold=True)

        text(24, 24, "Network capacities", 13, INK, bold=True)
        max_capacity = max(scenario.isp_capacity, scenario.floor_router_capacity * scenario.floors, self.current_result["total_demand"])
        bar(62, "ISP capacity", scenario.isp_capacity, max_capacity, BLUE)
        bar(122, "Router layer total", scenario.floor_router_capacity * scenario.floors, max_capacity, GOLD)
        bar(182, "Total apartment demand", self.current_result["total_demand"], max_capacity, RUST)
        bar(242, "Satisfied by max flow", self.current_result["satisfied"], max_capacity, TEAL)

        text(24, 326, f"Runtime: {self.current_result['runtime_ms']:.4f} ms", 11, MUTED)
        text(24, 354, "Bottleneck hint:", 11, INK, bold=True)
        hint = "ISP/gateway" if scenario.isp_capacity <= scenario.floor_router_capacity * scenario.floors else "router or apartment layer"
        text(126, 354, hint, 11, RUST if hint != "ISP/gateway" else BLUE, bold=True)


def main() -> None:
    app = WifiFlowApp()
    app.mainloop()


if __name__ == "__main__":
    main()
