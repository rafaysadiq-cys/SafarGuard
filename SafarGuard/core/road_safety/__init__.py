import tkinter as tk
import customtkinter as ctk

from gui.theme import COLOR_CARD, make_card, make_segmented
from core.road_safety.crash_causes import SafetyCausesTab
from core.road_safety.benchmarks import BenchmarksTab
from core.road_safety.simulator import SimulatorTab


class AnalyticsView(ctk.CTkFrame):
    """Tab 3 container coordinating the three analytics sub-tabs."""

    def __init__(self, parent, classifier_pipeline, network, segment_risks, on_view_route_callback=None):
        super().__init__(parent, fg_color="transparent")
        self.sub_names = ["Road Safety & Crash Causes", "Daily Commute Safety Benchmarks", "What-If Risk Simulator"]

        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill=tk.X, pady=(0, 8))
        make_segmented(nav, self.sub_names, self.sub_names[0], self._on_sub_selected, bg=COLOR_CARD, height=34).pack(anchor=tk.W)

        _, sub_in = make_card(self, pad=(12, 12), fill=tk.BOTH, expand=True)
        sub_in.grid_rowconfigure(0, weight=1)
        sub_in.grid_columnconfigure(0, weight=1)
        self.tab_safety = SafetyCausesTab(sub_in, classifier_pipeline)
        self.tab_benchmark = BenchmarksTab(sub_in, classifier_pipeline, network, on_view_route_callback)
        self.tab_simulator = SimulatorTab(sub_in, classifier_pipeline)
        for f in (self.tab_simulator, self.tab_benchmark, self.tab_safety):
            f.grid(row=0, column=0, sticky="nsew")
        self.tab_safety.tkraise()

        # Expose key attributes for direct integration/testing
        self.bench_rows_frame = self.tab_benchmark.bench_rows_frame
        self._set_bench_time = self.tab_benchmark._set_bench_time
        self._sim_inputs = self.tab_simulator._sim_inputs
        self._apply_sim_preset = self.tab_simulator._apply_sim_preset
        self.lbl_sim_verdict = self.tab_simulator.lbl_sim_verdict

    def _on_sub_selected(self, name: str):
        {
            self.sub_names[0]: self.tab_safety,
            self.sub_names[1]: self.tab_benchmark,
            self.sub_names[2]: self.tab_simulator,
        }.get(name, self.tab_safety).tkraise()
