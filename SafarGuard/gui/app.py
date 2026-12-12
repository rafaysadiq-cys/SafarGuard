import os
import sys
import tkinter as tk
import pandas as pd
import customtkinter as ctk
from PIL import Image

from gui.theme import (
    COLOR_BG, COLOR_CARD, COLOR_PANEL, COLOR_SAGE_DARK, COLOR_SAGE_MID, COLOR_TEXT, COLOR_MUTED,
    init_ctk_theme, make_card, make_label, make_button, make_segmented,
)
from core.map_view import MapCanvasView
from core.safe_route_finder import RouteControlPanel
from core.ai_route_player import AlgorithmPlayerPanel, compute_route_comparison
from core.road_safety import AnalyticsView
from core.risk_model import RiskClassifierPipeline
from core.graph import RoadNetwork


class SafeRouteDashboard(ctk.CTk):
    """Main SafarGuard window orchestrating the 3 primary sections and global scroll."""

    def __init__(self, network: RoadNetwork, locations_data: list[dict], roads_df, accidents_df, classifier: RiskClassifierPipeline):
        init_ctk_theme()
        super().__init__(fg_color=COLOR_BG)
        self.network, self.locations_data, self.roads_df, self.accidents_df, self.classifier = (
            network, locations_data, roads_df, accidents_df, classifier
        )
        self.title("SafarGuard - Safe Route & Risk Navigator")
        self.geometry("1420x900")
        self.minsize(1100, 720)

        self._header_logo_ctk = None
        self._setup_icons()
        self.current_time_period = "evening"
        self.segment_risks = self.classifier.predict_segment_risks(self.roads_df, time_period=self.current_time_period)
        self._player_needs_refresh = True

        self._build_header()
        self._build_tabs()
        self.bind_all("<MouseWheel>", self._on_global_mousewheel)
        self.after(0, self._maximize_on_start)
        self.after(100, lambda: self.map_view.set_data(segment_risks=self.segment_risks, show_heatmap=False, time_period=self.current_time_period))

    def _maximize_on_start(self):
        try:
            self.state("zoomed")
        except Exception:
            pass

    def _on_global_mousewheel(self, event):
        w = event.widget
        while w is not None:
            if hasattr(w, "_parent_canvas"):
                delta = event.delta
                step = (-1 if delta > 0 else 1) if abs(delta) < 120 else int(-1 * (delta / 120))
                w._parent_canvas.yview_scroll(step, "units")
                return "break"
            w = getattr(w, "master", None)

    def _get_asset_path(self, filename: str) -> str:
        base_dir = sys._MEIPASS if (getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_dir, "data", filename)

    def _setup_icons(self):
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("airuniversity.safarguard.ai.1.0")
            except Exception:
                pass
        for fn, action in [
            ("Logo.png", lambda p: setattr(self, "_header_logo_ctk", ctk.CTkImage(light_image=Image.open(p).convert("RGBA"), size=(44, 44)))),
            ("Logo.ico", lambda p: self.after(50, lambda: self.iconbitmap(p))),
        ]:
            path = self._get_asset_path(fn)
            if os.path.exists(path):
                try:
                    action(path)
                except Exception:
                    pass

    def _build_header(self):
        _, hdr = make_card(self, pad=(12, 8), fill=tk.X, padx=12, pady=(10, 6))
        col_left = ctk.CTkFrame(hdr, fg_color="transparent", corner_radius=8, cursor="hand2")
        col_left.pack(side=tk.LEFT)

        inner_brand = ctk.CTkFrame(col_left, fg_color="transparent", cursor="hand2")
        inner_brand.pack(padx=6, pady=4)

        widgets_to_bind = [col_left, inner_brand]
        if self._header_logo_ctk is not None:
            lbl_logo = ctk.CTkLabel(inner_brand, image=self._header_logo_ctk, text="", cursor="hand2")
            lbl_logo.pack(side=tk.LEFT, padx=(0, 10))
            widgets_to_bind.append(lbl_logo)

        brand = ctk.CTkFrame(inner_brand, fg_color="transparent", cursor="hand2")
        brand.pack(side=tk.LEFT)
        t_lbl = make_label(brand, "SafarGuard", "title", COLOR_TEXT, cursor="hand2")
        t_lbl.pack(anchor=tk.W)
        s_lbl = make_label(brand, "Smart Route & Road Safety Navigator", "subtitle", cursor="hand2")
        s_lbl.pack(anchor=tk.W, pady=(1, 0))
        widgets_to_bind.extend([brand, t_lbl, s_lbl])

        for w in widgets_to_bind:
            w.bind("<Button-1>", lambda _e: self._show_about_dialog())
            w.bind("<Enter>", lambda _e: col_left.configure(fg_color=COLOR_PANEL))
            w.bind("<Leave>", lambda _e: col_left.configure(fg_color="transparent"))

    def _show_about_dialog(self):
        dlg = ctk.CTkToplevel(self, fg_color=COLOR_BG)
        dlg.title("About SafarGuard")
        dlg.geometry("560x560")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        logo_ico = self._get_asset_path("Logo.ico")
        if os.path.exists(logo_ico):
            dlg.after(80, lambda: dlg.iconbitmap(logo_ico))

        _, pad = make_card(dlg, pad=(18, 16), fill=tk.BOTH, expand=True, padx=14, pady=14)

        top = ctk.CTkFrame(pad, fg_color="transparent")
        top.pack(fill=tk.X, pady=(0, 10))
        if self._header_logo_ctk is not None:
            ctk.CTkLabel(top, image=self._header_logo_ctk, text="").pack(side=tk.LEFT, padx=(0, 10))
        tcol = ctk.CTkFrame(top, fg_color="transparent")
        tcol.pack(side=tk.LEFT)
        make_label(tcol, "SafarGuard", "title", COLOR_TEXT).pack(anchor=tk.W)
        make_label(tcol, "Smart Route & Road Safety Navigator", "small").pack(anchor=tk.W, pady=(1, 0))

        for heading, body in [
            ("What is SafarGuard?",
             "SafarGuard helps drivers, students, and daily commuters find safer roads. Instead of showing only the shortest path, it checks road conditions and accident history to suggest a safer route."),
            ("How It Works",
             "• Road Risk Check: Looks at road type, surface quality, speed limit, street lighting, median cuts, and time of day.\n• Smart Route Finder: Balances distance and safety so you can avoid high-risk hotspots with minimal extra travel."),
            ("Main Features",
             "• Route Finder: Search locations, add new places, view estimated fuel cost (320 PKR/L) and travel time, and see turn-by-turn steps.\n• Contour Heatmap: Highlight high, medium, and low accident density zones on the map.\n• Route Replay & Risk Simulator: Watch how routes are chosen step by step, compare daily commutes, and test hypothetical road conditions."),
            ("Team & Supervision",
             "Air University Multan, Department of Cyber Security (Fall 2026)\nMembers: Maryam Ahmad (243626) & Abdul Rafay Sadiq (243705)\nInstructor: Mr. Muhammad Asadullah"),
        ]:
            _, sec = make_card(pad, panel=True, pad=(12, 8), fill=tk.X, pady=(0, 8))
            make_label(sec, heading, "bold", COLOR_TEXT).pack(anchor=tk.W)
            make_label(sec, body, "small", COLOR_MUTED, wraplength=410, justify=tk.LEFT).pack(anchor=tk.W, pady=(2, 0))

        make_button(pad, "Close", dlg.destroy, primary=True, width=110).pack(anchor=tk.E, pady=(4, 0))

    def _build_tabs(self):
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill=tk.X, padx=12, pady=(2, 4))
        self.tab_names = ["Safe Route Finder", "AI Route Player (How AI Thinks)", "Road Safety & Crash Causes"]
        self.tab_switcher = make_segmented(nav, self.tab_names, self.tab_names[0], self._on_tab_selected, bg=COLOR_CARD, height=36)
        self.tab_switcher.pack(anchor=tk.W)

        cont = ctk.CTkFrame(self, fg_color="transparent")
        cont.pack(fill=tk.BOTH, expand=True, padx=12, pady=(2, 10))
        cont.grid_rowconfigure(0, weight=1)
        cont.grid_columnconfigure(0, weight=1)
        self.tab_explorer = ctk.CTkFrame(cont, fg_color="transparent")
        self.tab_player = ctk.CTkFrame(cont, fg_color="transparent")
        self.tab_analytics = ctk.CTkFrame(cont, fg_color="transparent")

        scroll_exp = ctk.CTkScrollableFrame(self.tab_explorer, width=450, fg_color="transparent", scrollbar_button_color=COLOR_SAGE_MID, scrollbar_button_hover_color=COLOR_SAGE_DARK, corner_radius=0)
        scroll_exp.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.route_ctrl = RouteControlPanel(scroll_exp, self.locations_data, self.on_calculate_route, self.on_toggle_heatmap, self.network, self.on_location_added)
        self.route_ctrl.pack(fill=tk.BOTH, expand=True)
        self.map_view = MapCanvasView(self.tab_explorer, self.network, self.locations_data, self.roads_df, self.accidents_df, self.on_map_node_clicked)
        self.map_view.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        scroll_ply = ctk.CTkScrollableFrame(self.tab_player, width=450, fg_color="transparent", scrollbar_button_color=COLOR_SAGE_MID, scrollbar_button_hover_color=COLOR_SAGE_DARK, corner_radius=0)
        scroll_ply.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.player_panel = AlgorithmPlayerPanel(scroll_ply, self.locations_data, self.on_player_step_changed)
        self.player_panel.pack(fill=tk.BOTH, expand=True)
        self.player_map_view = MapCanvasView(self.tab_player, self.network, self.locations_data, self.roads_df, self.accidents_df)
        self.player_map_view.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.analytics_view = AnalyticsView(self.tab_analytics, self.classifier, self.network, self.segment_risks, self.on_view_benchmark_route)
        self.analytics_view.pack(fill=tk.BOTH, expand=True)

        self.active_tab_name = self.tab_names[0]
        for f in (self.tab_analytics, self.tab_player, self.tab_explorer):
            f.grid(row=0, column=0, sticky="nsew")
        self.tab_explorer.tkraise()

    def select_tab(self, tab_name: str):
        self.tab_switcher.set(tab_name)
        self._on_tab_selected(tab_name)

    def _on_tab_selected(self, name: str):
        self.active_tab_name = name
        if name == self.tab_names[0]:
            self.tab_explorer.tkraise()
        elif name == self.tab_names[1]:
            if getattr(self.player_panel, "astar_result", None) is None:
                sample = compute_route_comparison(self.network, "N01", "N41", lambda_risk=2.0, segment_risks=self.segment_risks)
                self.player_panel.set_results(sample.safest_route, sample.dijkstra_baseline)
                self._player_needs_refresh = False
            elif self._player_needs_refresh:
                self.player_map_view.set_data(segment_risks=self.segment_risks, time_period=self.current_time_period)
                self._player_needs_refresh = False
            self.tab_player.tkraise()
        else:
            self.tab_analytics.tkraise()

    def on_view_benchmark_route(self, start_id: str, dest_id: str, time_period: str):
        self.route_ctrl.set_start_node(start_id)
        self.route_ctrl.set_dest_node(dest_id)
        self.route_ctrl.set_time_period(time_period)
        self.select_tab(self.tab_names[0])
        self.on_calculate_route(start_id, dest_id, time_period, round(float(self.route_ctrl.scale_lambda.get()), 1))

    def on_calculate_route(self, start_id: str, dest_id: str, time_period: str, lambda_val: float, algo: str = "astar"):
        if not start_id or not dest_id:
            return
        if time_period != self.current_time_period:
            self.current_time_period = time_period
            self.segment_risks = self.classifier.predict_segment_risks(self.roads_df, time_period=self.current_time_period)
        comp = compute_route_comparison(self.network, start_id, dest_id, lambda_risk=lambda_val, segment_risks=self.segment_risks, algo=algo)
        self.route_ctrl.update_metrics_display(comp)
        self.map_view.set_data(self.segment_risks, comp.shortest_route, comp.safest_route, self.route_ctrl.var_heatmap.get(), time_period=self.current_time_period)
        self.player_panel.set_results(comp.safest_route, comp.dijkstra_baseline)
        self._player_needs_refresh = True
        if self.active_tab_name == self.tab_names[1]:
            self.player_map_view.set_data(segment_risks=self.segment_risks, time_period=self.current_time_period)
            self._player_needs_refresh = False

    def on_toggle_heatmap(self, show: bool):
        comp = self.route_ctrl.last_comparison
        self.map_view.set_data(self.segment_risks, comp.shortest_route if comp else None, comp.safest_route if comp else None, show, time_period=self.current_time_period)

    def on_player_step_changed(self, step):
        self.player_map_view.set_data(segment_risks=self.segment_risks, active_step=step)

    def on_map_node_clicked(self, node_id: str, action: str):
        (self.route_ctrl.set_start_node if action == "start" else self.route_ctrl.set_dest_node)(node_id)

    def on_location_added(self, new_loc: dict, new_road: dict):
        self.locations_data.append(new_loc)
        self.network.add_node(new_loc["node_id"], new_loc["name"], float(new_loc["latitude"]), float(new_loc["longitude"]))
        self.network.add_edge(
            segment_id=str(new_road["segment_id"]),
            u=str(new_road["from_node"]),
            v=str(new_road["to_node"]),
            length_km=float(new_road["length_km"]),
            bidirectional=True,
            road_name=str(new_road["road_name"]),
            road_type=str(new_road["road_type"]),
            surface_condition=str(new_road["surface_condition"]),
            speed_limit=int(new_road["speed_limit"]),
            lanes=int(new_road["lanes"]),
            traffic_density=str(new_road["traffic_density"]),
            lighting=str(new_road["lighting"]),
            junction_count=int(new_road["junction_count"]),
            risk_score=0.0,
        )
        self.roads_df = pd.concat([self.roads_df, pd.DataFrame([new_road])], ignore_index=True)
        self.segment_risks = self.classifier.predict_segment_risks(self.roads_df, time_period=self.current_time_period)
        self.player_panel.locations_dict[new_loc["node_id"]] = new_loc["name"]
        self.route_ctrl.refresh_locations(self.locations_data)
        self.map_view.segment_risks = self.segment_risks
        self.map_view.add_location_node(new_loc)
        self.player_map_view.segment_risks = self.segment_risks
        self.player_map_view.add_location_node(new_loc)
        self.route_ctrl.set_dest_node(new_loc["node_id"])
