import tkinter as tk
import pandas as pd
import customtkinter as ctk

from gui.theme import (
    COLOR_CARD, COLOR_PANEL, COLOR_TEXT, COLOR_SAGE_DARK, COLOR_SAGE_MID, COLOR_LOW_RISK,
    make_card, make_label, make_button, make_segmented, make_kpi_strip,
)
from core.risk_model import run_experiment_e1_e2


class BenchmarksTab(ctk.CTkFrame):
    """Sub-tab 2: Daily commute safety benchmarks across time windows with View Map jump."""

    def __init__(self, parent, classifier_pipeline, network, on_view_route_callback=None):
        super().__init__(parent, fg_color="transparent")
        self.pipeline = classifier_pipeline
        self.network = network
        self.on_view_route_callback = on_view_route_callback
        self.bench_time_period = "night"
        self._roads_df = pd.DataFrame([
            {
                "segment_id": e.segment_id, "road_type": e.road_type, "surface_condition": e.surface_condition,
                "speed_limit": e.speed_limit, "lanes": e.lanes, "traffic_density": e.traffic_density,
                "lighting": e.lighting, "junction_count": e.junction_count,
            }
            for e in self.network.edges.values()
        ])
        self._build_widgets()

    def _build_widgets(self):
        ctrl = ctk.CTkFrame(self, fg_color="transparent")
        ctrl.pack(fill=tk.X, pady=(0, 8))
        tcol = ctk.CTkFrame(ctrl, fg_color="transparent")
        tcol.pack(side=tk.LEFT)
        make_label(tcol, "Daily Commute Safety Benchmarks", "heading").pack(anchor=tk.W)
        make_label(tcol, "Click View Map on any commute row to inspect its safest vs shortest route.", "small").pack(anchor=tk.W)

        self.bench_time_seg = make_segmented(ctrl, ["Morning", "Afternoon", "Evening", "Night"], "Night", lambda v: self._set_bench_time(v.lower()))
        self.bench_time_seg.pack(side=tk.RIGHT)

        bkpis = make_kpi_strip(self, [
            ("routes", "Corridors Tested", "10 Routes", COLOR_TEXT),
            ("gain", "Avg. Safety Gain", "—", COLOR_LOW_RISK),
            ("zones", "Hotspots Avoided", "—", COLOR_LOW_RISK),
            ("detour", "Avg. Detour", "—", COLOR_TEXT),
        ], single_box=False)
        self.lbl_bkpi_routes, self.lbl_bkpi_gain = bkpis["routes"], bkpis["gain"]
        self.lbl_bkpi_zones, self.lbl_bkpi_detour = bkpis["zones"], bkpis["detour"]

        _, table_in = make_card(self, panel=True, pad=(10, 8), fill=tk.BOTH, expand=True)
        hdr = ctk.CTkFrame(table_in, fg_color="transparent")
        hdr.pack(fill=tk.X, padx=4, pady=(2, 4))
        for col_t, w in [("Commute Route", 300), ("Shortest", 90), ("Safest (AI)", 95), ("Detour", 145), ("Safety Gain", 110), ("Hotspots Avoided", 155), ("Action", 90)]:
            make_label(hdr, col_t, "bold", width=w, anchor="w").pack(side=tk.LEFT, padx=4)

        self.bench_rows_frame = ctk.CTkScrollableFrame(
            table_in, fg_color=COLOR_CARD, corner_radius=8,
            scrollbar_button_color=COLOR_SAGE_MID, scrollbar_button_hover_color=COLOR_SAGE_DARK,
        )
        self.bench_rows_frame.pack(fill=tk.BOTH, expand=True)
        self.after(200, self._run_experiments)

    def _set_bench_time(self, time_key: str):
        self.bench_time_period = time_key
        if self.bench_time_seg.get().lower() != time_key:
            self.bench_time_seg.set(time_key.capitalize())
        self._run_experiments()

    def _run_experiments(self):
        pairs = [("N13", "N41"), ("N01", "N41"), ("N09", "N41"), ("N16", "N41"), ("N01", "N10"), ("N13", "N10"), ("N02", "N36"), ("N17", "N41"), ("N14", "N27"), ("N07", "N13")]
        results = run_experiment_e1_e2(self.network, self.pipeline.predict_segment_risks(self._roads_df, time_period=self.bench_time_period), pairs)
        for w in self.bench_rows_frame.winfo_children():
            w.destroy()

        names = {
            ("N13", "N41"): "Cantt Station -> Air University (AUMC)", ("N01", "N41"): "Kutchery Chowk -> Air University (AUMC)",
            ("N09", "N41"): "Gulgasht -> Air University (AUMC)", ("N16", "N41"): "Nishtar Hospital -> Air University (AUMC)",
            ("N01", "N10"): "Kutchery Chowk -> BZU University Gate", ("N13", "N10"): "Cantt Station -> BZU University Gate",
            ("N02", "N36"): "Ghanta Ghar -> Bahawalpur Bypass", ("N17", "N41"): "Dera Adda -> Air University (AUMC)",
            ("N14", "N27"): "Aziz Hotel -> Northern Bypass", ("N07", "N13"): "Shah Rukn-e-Alam -> Cantt Station",
        }
        tg = ta = td = 0.0
        for idx, r in enumerate(results):
            s_id, d_id = r["start_node"], r["dest_node"]
            av = max(0, r["shortest_high_risk_segs"] - r["safest_high_risk_segs"])
            tg, ta, td = tg + r["risk_reduction_pct"], ta + av, td + r["extra_dist_pct"]
            row = ctk.CTkFrame(self.bench_rows_frame, fg_color=COLOR_PANEL if idx % 2 else COLOR_CARD, corner_radius=6)
            row.pack(fill=tk.X, pady=2)
            make_label(row, names.get((s_id, d_id), f"{s_id} -> {d_id}"), "body", width=300, anchor="w").pack(side=tk.LEFT, padx=4, pady=6)
            make_label(row, f"{r['shortest_dist_km']:.1f} km", "body", width=90, anchor="w").pack(side=tk.LEFT, padx=4)
            make_label(row, f"{r['safest_dist_km']:.1f} km", "bold", COLOR_LOW_RISK, width=95, anchor="w").pack(side=tk.LEFT, padx=4)
            make_label(row, f"+{r['extra_dist_pct']:.1f}% (+{int(r['extra_dist_km']*1000)} m)", "small", width=145, anchor="w").pack(side=tk.LEFT, padx=4)
            make_label(row, f"{r['risk_reduction_pct']:.0f}% Safer", "bold", COLOR_LOW_RISK, width=110, anchor="w").pack(side=tk.LEFT, padx=4)
            make_label(row, f"{av} hotspots avoided" if av > 0 else "Already safest", "small", width=155, anchor="w").pack(side=tk.LEFT, padx=4)
            make_button(
                row, "View Map",
                lambda u=s_id, v=d_id: self.on_view_route_callback and self.on_view_route_callback(u, v, self.bench_time_period),
                fg_color="transparent", border_width=0, text_color=COLOR_SAGE_DARK, width=78, height=26,
            ).pack(side=tk.LEFT, padx=4)

        n = max(len(results), 1)
        self.lbl_bkpi_routes.configure(text=f"{len(results)} Routes")
        self.lbl_bkpi_gain.configure(text=f"+{tg / n:.0f}% Safer")
        self.lbl_bkpi_zones.configure(text=f"{ta} Zones")
        self.lbl_bkpi_detour.configure(text=f"+{td / n:.1f}%")
