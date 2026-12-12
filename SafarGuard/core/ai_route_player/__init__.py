from dataclasses import dataclass
import tkinter as tk
import customtkinter as ctk

from core.graph import RoadNetwork
from core.ai_route_player.astar import SearchStep, SearchResult, astar_search
from core.ai_route_player.dijkstra import dijkstra_search
from core.ai_route_player.bfs import bfs_search
from gui.theme import (
    COLOR_TEXT, COLOR_SAGE_DARK, COLOR_LOW_RISK, COLOR_SHORTEST,
    make_card, make_label, make_button, make_segmented, make_slider, make_kpi_strip,
    AlgorithmPlayerController,
)


@dataclass
class DualRouteComparison:
    shortest_route: SearchResult
    safest_route: SearchResult
    dijkstra_baseline: SearchResult
    extra_distance_km: float
    extra_distance_pct: float
    risk_cost_reduction_pct: float
    shortest_high_risk_count: int
    safest_high_risk_count: int
    a_star_speedup_ratio: float
    a_star_node_reduction_pct: float


def compute_route_comparison(
    network: RoadNetwork,
    start_node: str,
    dest_node: str,
    lambda_risk: float = 2.0,
    segment_risks: dict[str, float] | None = None,
    algo: str = "astar",
) -> DualRouteComparison:
    shortest = astar_search(network, start_node, dest_node, lambda_risk=0.0, segment_risks=segment_risks)
    dijkstra = dijkstra_search(network, start_node, dest_node, lambda_risk=lambda_risk, segment_risks=segment_risks)
    if algo == "dijkstra":
        safest = dijkstra
    elif algo == "bfs":
        safest = bfs_search(network, start_node, dest_node, lambda_risk=lambda_risk, segment_risks=segment_risks)
    else:
        safest = astar_search(network, start_node, dest_node, lambda_risk=lambda_risk, segment_risks=segment_risks)

    dist_shortest, dist_safest = shortest.total_distance_km, safest.total_distance_km
    extra_dist = max(0.0, dist_safest - dist_shortest)
    extra_pct = (extra_dist / dist_shortest * 100.0) if dist_shortest > 0 else 0.0

    shortest_actual_cost, shortest_high = 0.0, 0
    if segment_risks:
        for seg in shortest.segment_ids:
            r = segment_risks.get(seg, 0.0)
            edge = network.get_edge(seg)
            shortest_actual_cost += (edge.length_km if edge else 1.0) * (1.0 + lambda_risk * r)
            if r >= 0.68:
                shortest_high += 1

    safest_high = sum(1 for seg in safest.segment_ids if segment_risks and segment_risks.get(seg, 0.0) >= 0.68)
    cost_red = max(0.0, (shortest_actual_cost - safest.total_cost) / shortest_actual_cost * 100.0) if shortest_actual_cost > 0 else 0.0
    speedup = round(dijkstra.execution_time_ms / max(shortest.execution_time_ms, 0.001), 2)
    node_red = round((dijkstra.nodes_expanded - safest.nodes_expanded) / dijkstra.nodes_expanded * 100.0, 1) if dijkstra.nodes_expanded > 0 else 0.0

    return DualRouteComparison(
        shortest_route=shortest,
        safest_route=safest,
        dijkstra_baseline=dijkstra,
        extra_distance_km=round(extra_dist, 3),
        extra_distance_pct=round(extra_pct, 1),
        risk_cost_reduction_pct=round(cost_red, 1),
        shortest_high_risk_count=shortest_high,
        safest_high_risk_count=safest_high,
        a_star_speedup_ratio=speedup,
        a_star_node_reduction_pct=node_red,
    )


class AlgorithmPlayerPanel(ctk.CTkFrame):
    """Tab 2 sidebar: A* vs Dijkstra playback controls, live node inspection, and race table."""

    def __init__(self, parent, locations_data: list[dict], on_step_changed_callback):
        super().__init__(parent, fg_color="transparent")
        self.locations_dict = {l["node_id"]: l["name"] for l in locations_data}
        self.on_step_changed_callback = on_step_changed_callback
        self.controller: AlgorithmPlayerController | None = None
        self.astar_result: SearchResult | None = None
        self.dijkstra_result: SearchResult | None = None
        self.active_algo_mode = "astar"
        self._build_widgets()

    def _build_widgets(self):
        _, ctrl_in = make_card(self, fill=tk.X, padx=4, pady=(2, 8))
        make_label(ctrl_in, "AI Search Playback", "heading").pack(anchor=tk.W, pady=(0, 8))
        self.seg_algo = make_segmented(ctrl_in, ["Smart AI (A*)", "Dijkstra"], "Smart AI (A*)", self._on_algo_mode_switched)
        self.seg_algo.pack(fill=tk.X, pady=(0, 8))

        row_btns = ctk.CTkFrame(ctrl_in, fg_color="transparent")
        row_btns.pack(fill=tk.X, pady=(0, 8))
        make_button(row_btns, "Restart", self._on_reset, width=72).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))
        make_button(row_btns, "Back", self._on_step_back, width=66).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
        self.btn_play = make_button(row_btns, "Play", self._on_toggle_play, primary=True, width=72)
        self.btn_play.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
        make_button(row_btns, "Next", self._on_step_forward, width=66).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 0))

        sliders = ctk.CTkFrame(ctrl_in, fg_color="transparent")
        sliders.pack(fill=tk.X)
        c1, c2 = ctk.CTkFrame(sliders, fg_color="transparent"), ctk.CTkFrame(sliders, fg_color="transparent")
        c1.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        c2.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(8, 0))
        self.lbl_step_progress = make_label(c1, "Step: 0 of 0", "small")
        self.lbl_step_progress.pack(anchor=tk.W)
        self.scale_step = make_slider(c1, 0, 1, 1, 0, self._on_scrubber_moved)
        self.scale_step.pack(fill=tk.X, pady=(4, 0))
        self.lbl_speed_val = make_label(c2, "Speed: 3x", "small")
        self.lbl_speed_val.pack(anchor=tk.W)
        self.scale_speed = make_slider(c2, 1.0, 8.0, 7, 3.0, self._on_speed_changed)
        self.scale_speed.pack(fill=tk.X, pady=(4, 0))

        _, insp_in = make_card(self, fill=tk.X, padx=4, pady=(0, 8))
        make_label(insp_in, "Live Node Inspection", "heading").pack(anchor=tk.W, pady=(0, 8))
        _, cur_in = make_card(insp_in, panel=True, pad=(10, 6), fill=tk.X, pady=(0, 8))
        make_label(cur_in, "Active Node", "small").pack(side=tk.LEFT)
        self.lbl_cur_node = make_label(cur_in, "—", "bold", COLOR_SAGE_DARK)
        self.lbl_cur_node.pack(side=tk.RIGHT)

        kpis = make_kpi_strip(insp_in, [("g", "g(n) Cost", "0.0 km", COLOR_TEXT), ("h", "h(n) Heuristic", "0.0 km", COLOR_TEXT), ("f", "f(n) Total", "—", COLOR_TEXT)])
        self.lbl_g_val, self.lbl_h_val, self.lbl_f_val = kpis["g"], kpis["h"], kpis["f"]

        q_hdr = ctk.CTkFrame(insp_in, fg_color="transparent")
        q_hdr.pack(fill=tk.X, pady=(2, 4))
        make_label(q_hdr, "Open Queue (Top Candidates)", "small").pack(side=tk.LEFT)
        self.lbl_closed_count = make_label(q_hdr, "Checked: 0", "small")
        self.lbl_closed_count.pack(side=tk.RIGHT)
        _, self.open_queue_inner = make_card(insp_in, panel=True, pad=(10, 6), fill=tk.X)

        _, race_in = make_card(self, fill=tk.X, padx=4, pady=(0, 4))
        make_label(race_in, "A* vs Dijkstra Race", "heading").pack(anchor=tk.W, pady=(0, 8))
        _, rt_in = make_card(race_in, panel=True, pad=(10, 8), fill=tk.X)
        hdr = ctk.CTkFrame(rt_in, fg_color="transparent")
        hdr.pack(fill=tk.X, pady=(0, 4))
        for txt, w in [("Algorithm", 120), ("Explored", 80), ("Time", 68), ("Type", 70)]:
            make_label(hdr, txt, "bold", width=w, anchor="w").pack(side=tk.LEFT)

        ra, rd = ctk.CTkFrame(rt_in, fg_color="transparent"), ctk.CTkFrame(rt_in, fg_color="transparent")
        ra.pack(fill=tk.X, pady=2)
        rd.pack(fill=tk.X, pady=2)
        make_label(ra, "Smart AI (A*)", "bold", COLOR_LOW_RISK, width=120, anchor="w").pack(side=tk.LEFT)
        self.lbl_race_astar_nodes = make_label(ra, "—", "body", width=80, anchor="w")
        self.lbl_race_astar_nodes.pack(side=tk.LEFT)
        self.lbl_race_astar_time = make_label(ra, "—", "body", width=68, anchor="w")
        self.lbl_race_astar_time.pack(side=tk.LEFT)
        make_label(ra, "Heuristic", "small", COLOR_SAGE_DARK, anchor="w").pack(side=tk.LEFT)

        make_label(rd, "Dijkstra", "bold", COLOR_SHORTEST, width=120, anchor="w").pack(side=tk.LEFT)
        self.lbl_race_dijkstra_nodes = make_label(rd, "—", "body", width=80, anchor="w")
        self.lbl_race_dijkstra_nodes.pack(side=tk.LEFT)
        self.lbl_race_dijkstra_time = make_label(rd, "—", "body", width=68, anchor="w")
        self.lbl_race_dijkstra_time.pack(side=tk.LEFT)
        make_label(rd, "Blind h=0", "small", anchor="w").pack(side=tk.LEFT)

        make_label(race_in, "f(n) = g(n) + h(n) • Haversine heuristic h(n) never overestimates true cost, guaranteeing optimality.", "small", wraplength=360, justify=tk.LEFT).pack(anchor=tk.W, pady=(8, 0))

    def set_results(self, astar_res: SearchResult, dijkstra_res: SearchResult):
        self.astar_result, self.dijkstra_result = astar_res, dijkstra_res
        self._load_active_controller()
        if astar_res and dijkstra_res:
            self.lbl_race_astar_nodes.configure(text=f"{astar_res.nodes_expanded} nodes")
            self.lbl_race_astar_time.configure(text=f"{astar_res.execution_time_ms:.1f} ms")
            self.lbl_race_dijkstra_nodes.configure(text=f"{dijkstra_res.nodes_expanded} nodes")
            self.lbl_race_dijkstra_time.configure(text=f"{dijkstra_res.execution_time_ms:.1f} ms")

    def _on_algo_mode_switched(self, choice: str):
        self.active_algo_mode = "astar" if "A*" in choice else "dijkstra"
        self._load_active_controller()

    def _load_active_controller(self):
        target = self.astar_result if self.active_algo_mode == "astar" else self.dijkstra_result
        if not target or not target.trace:
            self.controller = None
            self.lbl_step_progress.configure(text="Step: 0 of 0")
            return
        self.controller = AlgorithmPlayerController(target.trace)
        m = max(1, len(target.trace) - 1)
        self.scale_step.configure(from_=0, to=m, number_of_steps=m)
        self.scale_step.set(0)
        self._render_current_step()

    def _on_speed_changed(self, val):
        self.lbl_speed_val.configure(text=f"Speed: {int(round(float(val)))}x")
        if self.controller:
            self.controller.set_speed_fps(float(val))

    def _on_toggle_play(self):
        if not self.controller:
            return
        self.controller.is_playing = not self.controller.is_playing
        self.btn_play.configure(text="Pause" if self.controller.is_playing else "Play")
        if self.controller.is_playing:
            self._play_loop()

    def _play_loop(self):
        if self.controller and self.controller.is_playing:
            if self.controller.current_idx < self.controller.total_steps - 1:
                self.controller.step_forward()
                self.scale_step.set(self.controller.current_idx)
                self._render_current_step()
                self.after(self.controller.delay_ms, self._play_loop)
            else:
                self.controller.is_playing = False
                self.btn_play.configure(text="Play")

    def _stop_and_sync(self):
        self.controller.is_playing = False
        self.btn_play.configure(text="Play")
        self.scale_step.set(self.controller.current_idx)
        self._render_current_step()

    def _on_step_forward(self):
        if self.controller:
            self.controller.step_forward()
            self._stop_and_sync()

    def _on_step_back(self):
        if self.controller:
            self.controller.step_backward()
            self._stop_and_sync()

    def _on_reset(self):
        if self.controller:
            self.controller.reset()
            self._stop_and_sync()

    def _on_scrubber_moved(self, val):
        if self.controller:
            self.controller.current_idx = max(0, min(int(round(float(val))), self.controller.total_steps - 1))
            self._render_current_step()

    def _render_current_step(self):
        step = self.controller.get_current_step() if self.controller else None
        if not step:
            return
        self.lbl_step_progress.configure(text=f"Step: {self.controller.current_idx + 1} of {self.controller.total_steps}")
        self.lbl_cur_node.configure(text=f"{self.locations_dict.get(step.current_node, step.current_node)} ({step.current_node})")
        self.lbl_g_val.configure(text=f"{step.g_scores.get(step.current_node, 0.0):.1f} km")
        self.lbl_h_val.configure(text=f"{step.h_scores.get(step.current_node, 0.0):.1f} km")
        self.lbl_f_val.configure(text=f"{step.f_scores.get(step.current_node, 0.0):.1f} pts")

        for w in self.open_queue_inner.winfo_children():
            w.destroy()
        cands = sorted(step.open_set, key=lambda x: x[1])[:5]
        if not cands:
            make_label(self.open_queue_inner, "Queue Empty", "small").pack(anchor=tk.W)
        else:
            for nid, sc in cands:
                r = ctk.CTkFrame(self.open_queue_inner, fg_color="transparent")
                r.pack(fill=tk.X, pady=1)
                make_label(r, self.locations_dict.get(nid, nid), "small", COLOR_TEXT).pack(side=tk.LEFT)
                make_label(r, f"{sc:.1f} pts", "small").pack(side=tk.RIGHT)

        self.lbl_closed_count.configure(text=f"Checked: {len(step.closed_set)}")
        self.on_step_changed_callback(step)
