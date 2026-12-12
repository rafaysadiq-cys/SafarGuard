import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from gui.theme import (
    COLOR_BG, COLOR_BORDER, COLOR_TEXT, COLOR_MUTED, COLOR_SAGE_DARK, COLOR_SAGE_HOVER, COLOR_WHITE,
    COLOR_LOW_RISK, COLOR_MED_RISK, COLOR_HIGH_RISK, COLOR_SHORTEST,
    FONT_BODY,
    make_card, make_label, make_button, make_dropdown, make_segmented, make_slider, make_kpi_strip,
)
from core.ai_route_player import DualRouteComparison
from core.data_loader import save_new_location, DEFAULT_DATA_DIR
from core.graph import RoadNetwork


class AddLocationDialog(ctk.CTkToplevel):
    """Modal dialog to add a new Multan junction and connect it to the road network."""

    def __init__(self, parent, loc_options: list[str], on_saved_callback):
        super().__init__(parent, fg_color=COLOR_BG)
        self.title("Add New Location")
        self.geometry("430x460")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.on_saved_callback = on_saved_callback
        import os
        ico = os.path.join(DEFAULT_DATA_DIR, "Logo.ico")
        if os.path.exists(ico):
            self.after(80, lambda: self.iconbitmap(ico))

        _, pad = make_card(self, pad=(16, 14), fill=tk.BOTH, expand=True, padx=14, pady=14)
        make_label(pad, "Add New Junction / Location", "heading").pack(anchor=tk.W, pady=(0, 10))

        make_label(pad, "Location Name", "small").pack(anchor=tk.W)
        self.ent_name = ctk.CTkEntry(pad, placeholder_text="e.g., Model Town Chowk", fg_color=COLOR_WHITE, border_color=COLOR_BORDER, border_width=1, text_color=COLOR_TEXT, height=34, corner_radius=8)
        self.ent_name.pack(fill=tk.X, pady=(2, 8))

        coords = ctk.CTkFrame(pad, fg_color="transparent")
        coords.pack(fill=tk.X, pady=(0, 8))
        c1, c2 = ctk.CTkFrame(coords, fg_color="transparent"), ctk.CTkFrame(coords, fg_color="transparent")
        c1.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        c2.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(6, 0))
        make_label(c1, "Latitude (Multan)", "small").pack(anchor=tk.W)
        self.ent_lat = ctk.CTkEntry(c1, fg_color=COLOR_WHITE, border_color=COLOR_BORDER, border_width=1, text_color=COLOR_TEXT, height=34, corner_radius=8)
        self.ent_lat.insert(0, "30.1950")
        self.ent_lat.pack(fill=tk.X, pady=(2, 0))
        make_label(c2, "Longitude (Multan)", "small").pack(anchor=tk.W)
        self.ent_lon = ctk.CTkEntry(c2, fg_color=COLOR_WHITE, border_color=COLOR_BORDER, border_width=1, text_color=COLOR_TEXT, height=34, corner_radius=8)
        self.ent_lon.insert(0, "71.4700")
        self.ent_lon.pack(fill=tk.X, pady=(2, 0))

        make_label(pad, "Connect To Nearest Junction", "small").pack(anchor=tk.W)
        self.dd_connect = make_dropdown(pad, loc_options, loc_options[0] if loc_options else "")
        self.dd_connect.pack(fill=tk.X, pady=(2, 8))

        attrs = ctk.CTkFrame(pad, fg_color="transparent")
        attrs.pack(fill=tk.X, pady=(0, 12))
        attrs.columnconfigure(0, weight=1)
        attrs.columnconfigure(1, weight=1)
        self.dd_type = self._grid_dd(attrs, 0, 0, "Road Type", ["Arterial", "Local", "Highway", "Ring Road"], "Arterial")
        self.dd_surface = self._grid_dd(attrs, 0, 1, "Surface", ["Good", "Fair", "Poor"], "Good")
        self.dd_light = self._grid_dd(attrs, 1, 0, "Lighting", ["Good", "Poor", "None"], "Good")
        self.dd_speed = self._grid_dd(attrs, 1, 1, "Speed (km/h)", ["40", "50", "60", "70", "80"], "50")

        btns = ctk.CTkFrame(pad, fg_color="transparent")
        btns.pack(fill=tk.X, pady=(4, 0))
        make_button(btns, "Cancel", self.destroy, width=90).pack(side=tk.LEFT)
        make_button(btns, "Save Location", self._on_save, primary=True).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(8, 0))

    def _grid_dd(self, parent, r, c, title, vals, default):
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 4, 4 if c == 0 else 0), pady=4)
        make_label(cell, title, "small").pack(anchor=tk.W)
        dd = make_dropdown(cell, vals, default)
        dd.pack(fill=tk.X, pady=(2, 0))
        return dd

    def _on_save(self):
        name = self.ent_name.get().strip()
        if not name:
            messagebox.showwarning("Missing Name", "Please enter a location name.", parent=self)
            return
        try:
            lat = float(self.ent_lat.get().strip())
            lon = float(self.ent_lon.get().strip())
        except ValueError:
            messagebox.showwarning("Invalid Coordinates", "Please enter valid numeric Latitude and Longitude.", parent=self)
            return

        connect_id = self.dd_connect.get().split(" - ")[0]
        new_loc, new_road = save_new_location(
            name=name,
            latitude=lat,
            longitude=lon,
            connect_to_id=connect_id,
            road_type=self.dd_type.get(),
            surface_condition=self.dd_surface.get(),
            lighting=self.dd_light.get(),
            speed_limit=int(self.dd_speed.get()),
        )
        self.destroy()
        if self.on_saved_callback:
            self.on_saved_callback(new_loc, new_road)


class RouteControlPanel(ctk.CTkFrame):
    """Tab 1 sidebar: location search, trip inputs, priority slider, KPI summary, and route steps."""

    def __init__(self, parent, locations_data: list[dict], on_route_calculated_callback, on_heatmap_toggle_callback, network: RoadNetwork = None, on_add_location_callback=None):
        super().__init__(parent, fg_color="transparent")
        self.on_route_calculated_callback = on_route_calculated_callback
        self.on_heatmap_toggle_callback = on_heatmap_toggle_callback
        self.on_add_location_callback = on_add_location_callback
        self.network = network

        self.loc_options = [f"{l['node_id']} - {l['name']}" for l in locations_data]
        self.start_options = ["-- Select Start Location --"] + self.loc_options
        self.dest_options = ["-- Select Destination --"] + self.loc_options
        self.id_to_name = {l["node_id"]: l["name"] for l in locations_data}
        self.time_options = ["morning (8 AM Rush Hour)", "afternoon (2 PM Daytime)", "evening (6 PM Rush Hour)", "night (10 PM Darkness)"]
        self.algo_options = ["A* Search (AI)", "Dijkstra (Shortest)", "BFS (Fewest Stops)"]
        self.last_comparison: DualRouteComparison | None = None
        self._build_widgets()

    def _build_widgets(self):
        _, in_pad = make_card(self, fill=tk.X, padx=4, pady=(2, 8))
        hdr_row = ctk.CTkFrame(in_pad, fg_color="transparent")
        hdr_row.pack(fill=tk.X, pady=(0, 8))
        make_label(hdr_row, "Plan Your Daily Trip", "heading").pack(side=tk.LEFT)
        make_button(hdr_row, "+ Add Location", self._open_add_location, width=112, height=28).pack(side=tk.RIGHT)

        self.var_search = tk.StringVar()
        self.entry_search = ctk.CTkEntry(
            in_pad, placeholder_text="Search chowk, road, or landmark...",
            fg_color=COLOR_WHITE, border_color=COLOR_BORDER, border_width=1,
            text_color=COLOR_TEXT, placeholder_text_color=COLOR_MUTED, corner_radius=8, font=FONT_BODY, height=34,
        )
        self.entry_search.pack(fill=tk.X, pady=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda _e: self._update_search_results())

        self.search_results_frame = ctk.CTkFrame(in_pad, fg_color="transparent", height=0)

        _, ep_in = make_card(in_pad, panel=True, pad=(10, 8), fill=tk.X, pady=(0, 10))
        make_label(ep_in, "Start Location", "small").pack(anchor=tk.W)
        self.combo_start = make_dropdown(ep_in, self.start_options, self.start_options[0], lambda _: self._trigger_calculation())
        self.combo_start.pack(fill=tk.X, pady=(2, 6))
        make_label(ep_in, "Destination", "small").pack(anchor=tk.W)
        self.combo_dest = make_dropdown(ep_in, self.dest_options, self.dest_options[0], lambda _: self._trigger_calculation())
        self.combo_dest.pack(fill=tk.X, pady=(2, 2))

        _, tm_in = make_card(in_pad, panel=True, pad=(10, 8), fill=tk.X, pady=(0, 10))
        make_label(tm_in, "Travel Time of Day", "small").pack(anchor=tk.W)
        self.combo_time = make_dropdown(tm_in, self.time_options, self.time_options[2], lambda _: self._trigger_calculation())
        self.combo_time.pack(fill=tk.X, pady=(2, 6))
        make_label(tm_in, "Search Algorithm", "small").pack(anchor=tk.W)
        self.combo_algo = make_dropdown(tm_in, self.algo_options, self.algo_options[0], lambda _: self._trigger_calculation())
        self.combo_algo.pack(fill=tk.X, pady=(2, 2))

        make_label(in_pad, "Safety Priority", "small").pack(anchor=tk.W, pady=(0, 4))
        self.seg_priority = make_segmented(in_pad, ["Fastest", "Safest"], "Safest", self._on_priority_selected)
        self.seg_priority.pack(fill=tk.X, pady=(0, 8))

        row_lbl = ctk.CTkFrame(in_pad, fg_color="transparent")
        row_lbl.pack(fill=tk.X, pady=(2, 2))
        make_label(row_lbl, "Danger Avoidance", "small").pack(side=tk.LEFT)
        self.lbl_lambda_desc = make_label(row_lbl, "Recommended Safe (2.0)", "small", COLOR_SAGE_DARK)
        self.lbl_lambda_desc.pack(side=tk.RIGHT)

        self.scale_lambda = make_slider(in_pad, 0.0, 5.0, 50, 2.0, self._on_slider_moved)
        self.scale_lambda.pack(fill=tk.X, pady=(2, 10))

        self.var_heatmap = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            in_pad, text="Show Accident Heatmap on Map", variable=self.var_heatmap,
            command=lambda: self.on_heatmap_toggle_callback(self.var_heatmap.get()),
            fg_color=COLOR_SAGE_DARK, hover_color=COLOR_SAGE_HOVER, border_color=COLOR_BORDER,
            text_color=COLOR_TEXT, font=FONT_BODY, corner_radius=6,
        ).pack(anchor=tk.W, pady=(0, 10))

        row_act = ctk.CTkFrame(in_pad, fg_color="transparent")
        row_act.pack(fill=tk.X)
        make_button(row_act, "Swap", self._swap_endpoints, width=76).pack(side=tk.LEFT, padx=(0, 6))
        make_button(row_act, "Find Safe Route", self._trigger_calculation, primary=True).pack(side=tk.RIGHT, fill=tk.X, expand=True)

        _, res_pad = make_card(self, fill=tk.BOTH, expand=True, padx=4, pady=(0, 4))
        make_label(res_pad, "Route Summary", "heading").pack(anchor=tk.W, pady=(0, 6))
        _, banner_in = make_card(res_pad, panel=True, pad=(10, 8), fill=tk.X, pady=(0, 8))
        self.lbl_banner = make_label(banner_in, "Select a Start and Destination above to calculate the safest route.", "body", COLOR_MUTED, wraplength=360, justify=tk.LEFT)
        self.lbl_banner.pack(anchor=tk.W)

        self.metrics_container = ctk.CTkFrame(res_pad, fg_color="transparent", height=0)
        self.metrics_container.pack(fill=tk.X, pady=2)
        make_label(res_pad, "Route Steps", "bold", COLOR_MUTED).pack(anchor=tk.W, pady=(8, 4))
        self.timeline_container = ctk.CTkFrame(res_pad, fg_color="transparent", height=0)
        self.timeline_container.pack(fill=tk.BOTH, expand=True)

    def _update_search_results(self):
        for w in self.search_results_frame.winfo_children():
            w.destroy()
        q = (self.entry_search.get() or self.var_search.get()).strip().lower()
        if not q:
            self.search_results_frame.pack_forget()
            return
        self.search_results_frame.pack(fill=tk.X, pady=(0, 8), after=self.entry_search)
        matches = [opt for opt in self.loc_options if q in opt.lower()][:5]
        if not matches:
            make_label(self.search_results_frame, "No matching locations", "small").pack(anchor=tk.W, pady=2)
            return
        for opt in matches:
            nid = opt.split(" - ")[0]
            _, inner = make_card(self.search_results_frame, panel=True, pad=(8, 4), fill=tk.X, pady=2)
            make_label(inner, opt, "small", COLOR_TEXT).pack(side=tk.LEFT)
            make_button(inner, "Dest", lambda n=nid: self._pick_search(n, "dest"), width=48, height=24).pack(side=tk.RIGHT, padx=(3, 0))
            make_button(inner, "Start", lambda n=nid: self._pick_search(n, "start"), width=48, height=24).pack(side=tk.RIGHT)

    def _open_add_location(self):
        AddLocationDialog(self, self.loc_options, self.on_add_location_callback)

    def refresh_locations(self, locations_data: list[dict]):
        self.loc_options = [f"{l['node_id']} - {l['name']}" for l in locations_data]
        self.start_options = ["-- Select Start Location --"] + self.loc_options
        self.dest_options = ["-- Select Destination --"] + self.loc_options
        self.id_to_name = {l["node_id"]: l["name"] for l in locations_data}
        self.combo_start.set_values(self.start_options)
        self.combo_dest.set_values(self.dest_options)

    def _pick_search(self, nid: str, role: str):
        self.var_search.set("")
        self.entry_search.delete(0, tk.END)
        self.search_results_frame.pack_forget()
        (self.set_start_node if role == "start" else self.set_dest_node)(nid)

    def set_start_node(self, nid: str):
        for opt in self.start_options:
            if opt.startswith(nid + " "):
                self.combo_start.set(opt)
                break
        self._trigger_calculation()

    def set_dest_node(self, nid: str):
        for opt in self.dest_options:
            if opt.startswith(nid + " "):
                self.combo_dest.set(opt)
                break
        self._trigger_calculation()

    def set_time_period(self, time_period: str):
        for val in self.time_options:
            if val.startswith(time_period):
                self.combo_time.set(val)
                break

    def _on_priority_selected(self, choice: str):
        val = 0.0 if choice == "Fastest" else 2.0
        self.scale_lambda.set(val)
        self._update_lambda_label(val)
        self._trigger_calculation()

    def _on_slider_moved(self, val):
        v = float(val)
        self._update_lambda_label(v)
        self.seg_priority.set("Fastest" if v <= 0.3 else "Safest")

    def _update_lambda_label(self, val: float):
        txt = "Fastest Route Only" if val <= 0.3 else ("Recommended Safe" if val <= 2.5 else "Maximum Danger Avoidance")
        self.lbl_lambda_desc.configure(text=f"{txt} ({val:.1f})")

    def _swap_endpoints(self):
        s_val, d_val = self.combo_start.get(), self.combo_dest.get()
        if not s_val.startswith("--") and not d_val.startswith("--"):
            self.combo_start.set(d_val)
            self.combo_dest.set(s_val)
            self._trigger_calculation()

    def _selected_algo_key(self) -> str:
        val = self.combo_algo.get()
        if val.startswith("Dijkstra"):
            return "dijkstra"
        if val.startswith("BFS"):
            return "bfs"
        return "astar"

    def _trigger_calculation(self):
        s_val, d_val = self.combo_start.get(), self.combo_dest.get()
        if s_val.startswith("--") or d_val.startswith("--"):
            return
        start_id, dest_id = s_val.split(" - ")[0], d_val.split(" - ")[0]
        if start_id == dest_id:
            self.lbl_banner.configure(text="Please choose a different destination than your start location.", text_color=COLOR_MED_RISK)
            return
        self.on_route_calculated_callback(start_id, dest_id, self.combo_time.get().split()[0], round(float(self.scale_lambda.get()), 1), self._selected_algo_key())

    def _compute_transit_stats(self, route_result, time_str="evening"):
        if not route_result or not route_result.success:
            return 0.0, 0.0, 0.0
        mult = {"morning": 0.75, "afternoon": 0.90, "evening": 0.70, "night": 0.95}.get(time_str, 0.80)
        mins = 0.0
        for seg_id in route_result.segment_ids:
            edge = self.network.get_edge(seg_id) if self.network else None
            speed = (max(18.0, edge.speed_limit * mult) * (0.85 if edge.traffic_density == "High" else 1.0)) if edge else 35.0
            mins += ((edge.length_km if edge else 1.0) / speed) * 60.0
        fuel_l = route_result.total_distance_km / 14.5
        return round(mins, 1), round(fuel_l, 2), round(fuel_l * 320.0, 0)

    def update_metrics_display(self, comparison: DualRouteComparison):
        self.last_comparison = comparison
        for c in (self.metrics_container, self.timeline_container):
            for w in c.winfo_children():
                w.destroy()

        s, r = comparison.shortest_route, comparison.safest_route
        tkey = self.combo_time.get().split()[0]
        r_time, _, r_cost = self._compute_transit_stats(r, tkey)
        s_time, _, _ = self._compute_transit_stats(s, tkey)
        avoided = max(0, comparison.shortest_high_risk_count - comparison.safest_high_risk_count)

        make_kpi_strip(self.metrics_container, [
            ("time", "Est. Time", f"{r_time:.0f} mins", COLOR_SAGE_DARK),
            ("fuel", "Fuel (320/L)", f"Rs {r_cost:.0f}", COLOR_TEXT),
            ("avoid", "Avoided", f"{avoided} Hotspots", COLOR_LOW_RISK if avoided > 0 else COLOR_SAGE_DARK),
        ])

        advisories = {
            "night": "Night Alert: Reduced lighting on Bahawalpur Rd; Safest corridor eliminates dark freight cuts.",
            "evening": "Evening Alert: Heavy rush hour around Kutchery & BCG; Safest route uses bypass flow.",
            "morning": "Morning Alert: Peak student & office traffic; Steady transit speeds via Southern Link.",
            "afternoon": "Daytime: Smooth conditions; Normal speed corridor navigation active.",
        }
        make_label(self.metrics_container, advisories.get(tkey, ""), "small", wraplength=360, justify=tk.LEFT).pack(anchor=tk.W, pady=(2, 6))

        algo_tag = {"astar": "Safest (A*)", "dijkstra": "Dijkstra", "bfs": "BFS (Stops)"}.get(self._selected_algo_key(), "Safest (AI)")
        for lt, lc, rt, rc, bold in [
            (f"{algo_tag}  •  {r.total_distance_km:.1f} km  •  {r_time:.0f} min", COLOR_LOW_RISK, "LOW RISK", COLOR_LOW_RISK, True),
            (f"Shortest  •  {s.total_distance_km:.1f} km  •  {s_time:.0f} min", COLOR_SHORTEST,
             f"{comparison.shortest_high_risk_count} HOTSPOTS" if comparison.shortest_high_risk_count > 0 else "MODERATE",
             COLOR_HIGH_RISK if comparison.shortest_high_risk_count > 0 else COLOR_MED_RISK, False),
        ]:
            _, rin = make_card(self.metrics_container, panel=True, pad=(10, 6), fill=tk.X, pady=2)
            make_label(rin, lt, "bold" if bold else "body", lc).pack(side=tk.LEFT)
            make_label(rin, rt, "small", rc).pack(side=tk.RIGHT)

        msg = (f"Safest Route avoids {avoided} dangerous crash zones by driving only {int(round(comparison.extra_distance_km*1000))} m extra (+{comparison.extra_distance_pct}% detour)."
               if avoided > 0 else "The shortest path is already safe with no dangerous accident hotspots on this corridor.")
        self.lbl_banner.configure(text=msg, text_color=COLOR_LOW_RISK)

        if not r or not r.success or len(r.path) < 2:
            make_label(self.timeline_container, "No route calculated yet.", "small").pack(anchor=tk.W)
            return
        make_label(self.timeline_container, f"START: {self.id_to_name.get(r.path[0], r.path[0])}", "bold", COLOR_LOW_RISK).pack(anchor=tk.W, pady=(2, 2))
        for i in range(len(r.path) - 1):
            v = r.path[i + 1]
            edge = self.network.get_edge(r.segment_ids[i]) if (self.network and i < len(r.segment_ids)) else None
            risk_val = edge.risk_score if edge else 0.0
            b_txt, b_fg = ("Danger", COLOR_HIGH_RISK) if risk_val >= 0.68 else (("Caution", COLOR_MED_RISK) if risk_val >= 0.35 else ("Safe", COLOR_LOW_RISK))
            row = ctk.CTkFrame(self.timeline_container, fg_color="transparent")
            row.pack(fill=tk.X, pady=2)
            make_label(row, f"{i + 1}. {edge.road_name if edge else 'Link'} -> {self.id_to_name.get(v, v).replace('Chowk', '').strip()}", "small", COLOR_TEXT).pack(anchor=tk.W)
            sub = ctk.CTkFrame(row, fg_color="transparent")
            sub.pack(anchor=tk.W, padx=(14, 0))
            make_label(sub, f"{(edge.length_km if edge else 1.0):.1f} km  •  ", "small").pack(side=tk.LEFT)
            make_label(sub, b_txt, "small", b_fg).pack(side=tk.LEFT)
        make_label(self.timeline_container, f"ARRIVE: {self.id_to_name.get(r.path[-1], r.path[-1])}", "bold", COLOR_HIGH_RISK).pack(anchor=tk.W, pady=(4, 2))
