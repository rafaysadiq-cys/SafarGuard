import threading
import tkinter as tk
import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.patheffects as pe
import numpy as np

from gui.theme import (
    COLOR_CARD, COLOR_BORDER, COLOR_TEXT, COLOR_SAGE_DARK,
    make_label, make_button,
)
from core.graph import RoadNetwork

COLOR_MAP_BG = "#FFFFFF"
COLOR_ROAD_CASING = "#E2E8F0"
COLOR_ROAD_SAFE = "#488268"
COLOR_ROAD_CAUTION = "#D99B26"
COLOR_ROAD_DANGER = "#C54E41"
COLOR_SAFEST_GLOW = "#A9DFBF"
COLOR_SAFEST_CORE = "#196F3D"
COLOR_SHORTEST_CORE = "#2471A3"


def _gaussian_blur_2d(grid: np.ndarray, sigma: float = 10.0) -> np.ndarray:
    radius = int(3 * sigma)
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    kernel = np.exp(-(x ** 2) / (2 * sigma ** 2))
    kernel /= kernel.sum()
    blurred = np.apply_along_axis(lambda r: np.convolve(r, kernel, mode="same"), 1, grid)
    return np.apply_along_axis(lambda c: np.convolve(c, kernel, mode="same"), 0, blurred)


class MapCanvasView(ctk.CTkFrame):
    """Interactive Multan road network map with risk overlays, route comparison, and heatmap."""

    def __init__(self, parent, network: RoadNetwork, locations_data: list[dict], roads_df, accidents_df, on_node_clicked_callback=None):
        super().__init__(parent, fg_color=COLOR_CARD, corner_radius=12, border_width=1, border_color=COLOR_BORDER)
        self.network = network
        self.locations_dict = {loc["node_id"]: loc for loc in locations_data}
        self.roads_df, self.accidents_df = roads_df, accidents_df
        self.on_node_clicked_callback = on_node_clicked_callback

        self.show_heatmap = False
        self.current_time_period = "evening"
        self.segment_risks: dict[str, float] = {}
        self.shortest_result = self.safest_result = self.active_step = None
        self.current_xlim, self.current_ylim = (6, 110), (8, 96)
        self.hover_annotation = None
        self._heatmap_cache: dict[str, np.ndarray] = {}

        self.disp_coords = {nid: self._project_display(loc["latitude"], loc["longitude"]) for nid, loc in self.locations_dict.items()}
        self._build_canvas()
        self.draw_map()

        self.canvas.mpl_connect("button_press_event", self._on_canvas_click)
        self.canvas.mpl_connect("motion_notify_event", self._on_canvas_hover)
        self.canvas.mpl_connect("axes_leave_event", self._on_canvas_leave)
        threading.Thread(target=lambda: [self._get_heatmap_density(p) for p in ("evening", "morning", "afternoon", "night", "all")], daemon=True).start()

    def _project_display(self, lat: float, lon: float) -> tuple[float, float]:
        x = 10.0 + (lon - 71.432) / (71.515 - 71.432) * 80.0
        y = (46.0 + (lat - 30.165) / (30.270 - 30.165) * 46.0) if lat >= 30.165 else (18.0 + (lat - 29.960) / (30.165 - 29.960) * 28.0)
        return round(x, 2), round(y, 2)

    def _build_canvas(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill=tk.X, side=tk.TOP, padx=14, pady=(10, 6))

        tcol = ctk.CTkFrame(hdr, fg_color="transparent")
        tcol.pack(side=tk.LEFT)
        make_label(tcol, "Route & Safety Map", "heading").pack(anchor=tk.W)
        make_label(tcol, "Left-Click: Start  •  Right-Click: Goal", "small").pack(anchor=tk.W)

        zoom_box = ctk.CTkFrame(hdr, fg_color="transparent")
        zoom_box.pack(side=tk.RIGHT)
        for txt, w, xlim, ylim in [
            ("Full City", 80, (6, 110), (8, 96)),
            ("Urban Core", 92, (8, 85), (46, 96)),
            ("Highway", 78, (42, 98), (8, 55)),
            ("Reset", 66, (6, 110), (8, 96)),
        ]:
            make_button(zoom_box, txt, lambda x=xlim, y=ylim: self.set_view_bounds(x, y), width=w).pack(side=tk.LEFT, padx=3)

        canvas_host = tk.Frame(self, bg=COLOR_CARD, highlightthickness=0, bd=0)
        canvas_host.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))
        self.fig = Figure(figsize=(9.4, 6.8), dpi=100, facecolor=COLOR_MAP_BG)
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.03)
        self.canvas = FigureCanvasTkAgg(self.fig, master=canvas_host)
        self.canvas.get_tk_widget().configure(highlightthickness=0, bg=COLOR_CARD)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _get_heatmap_density(self, time_period: str | None = None) -> np.ndarray:
        cache_key = time_period or "all"
        if cache_key in self._heatmap_cache:
            return self._heatmap_cache[cache_key]

        df = self.accidents_df
        if df is None or len(df) == 0:
            return np.zeros((240, 280), dtype=np.float32)
        if time_period and time_period != "all":
            sub = df[df["time_period"] == time_period]
            if len(sub) >= 15:
                df = sub

        seg_endpoints = {
            str(r["segment_id"]): (self.disp_coords[str(r["from_node"])], self.disp_coords[str(r["to_node"])])
            for _, r in self.roads_df.iterrows()
            if str(r["from_node"]) in self.disp_coords and str(r["to_node"]) in self.disp_coords
        }

        xs, ys, ws = [], [], []
        sev_w = {"fatal": 3.6, "serious": 2.2, "minor": 1.0}
        for _, acc in df.iterrows():
            seg = str(acc["segment_id"])
            if seg in seg_endpoints:
                p1, p2 = seg_endpoints[seg]
                w = sev_w.get(str(acc["severity"]).lower(), 1.0)
                t_base = 0.25 + (hash(str(acc.get("accident_id", seg))) % 500) / 1000.0
                for dt in (-0.14, -0.07, 0.0, 0.07, 0.14):
                    t = np.clip(t_base + dt, 0.05, 0.95)
                    xs.append(p1[0] + t * (p2[0] - p1[0]))
                    ys.append(p1[1] + t * (p2[1] - p1[1]))
                    ws.append(w / 5.0)

        grid_x, grid_y = 280, 240
        H, _, _ = np.histogram2d(xs, ys, bins=[grid_x, grid_y], range=[(6, 110), (8, 96)], weights=ws)
        density = _gaussian_blur_2d(H.T, sigma=7.5)
        pos = density > 0
        p98 = np.percentile(density[pos], 98) if np.any(pos) else 1.0
        d_norm = (np.clip(density / max(p98, 1e-6), 0.0, 1.0) ** 0.72).astype(np.float32)
        self._heatmap_cache[cache_key] = d_norm
        return d_norm

    def set_data(self, segment_risks: dict[str, float], shortest_res=None, safest_res=None, show_heatmap=False, active_step=None, time_period: str = "evening"):
        self.segment_risks = segment_risks
        self.shortest_result, self.safest_result = shortest_res, safest_res
        self.show_heatmap, self.active_step, self.current_time_period = show_heatmap, active_step, time_period
        self.draw_map()

    def draw_map(self):
        self.ax.clear()
        self.ax.set_facecolor(COLOR_MAP_BG)
        text_halo = [pe.withStroke(linewidth=3.2, foreground=COLOR_MAP_BG)]

        active_start = self.safest_result.path[0] if (self.safest_result and self.safest_result.success and self.safest_result.path) else None
        active_dest = self.safest_result.path[-1] if (self.safest_result and self.safest_result.success and self.safest_result.path) else None

        if self.show_heatmap:
            d_norm = self._get_heatmap_density(self.current_time_period)
            xs_grid = np.linspace(6, 110, d_norm.shape[1])
            ys_grid = np.linspace(8, 96, d_norm.shape[0])
            levels = [0.14, 0.24, 0.36, 0.48, 0.60, 0.72, 0.84, 0.94, 1.08]
            contour_colors = ["#FEF3C7", "#FDE68A", "#FCD34D", "#FDBA74", "#FB923C", "#F87171", "#EF4444", "#DC2626"]
            self.ax.contourf(xs_grid, ys_grid, d_norm, levels=levels, colors=contour_colors, alpha=0.68, zorder=1)
            self.ax.contour(xs_grid, ys_grid, d_norm, levels=levels[:-1], colors="#FFFFFF", linewidths=0.7, alpha=0.45, zorder=1)
            self.ax.scatter([], [], s=64, color="#EF4444", label="High Density")
            self.ax.scatter([], [], s=64, color="#FB923C", label="Medium Density")
            self.ax.scatter([], [], s=64, color="#FDE68A", label="Low Density")

        has_route = bool((self.safest_result and self.safest_result.success) or (self.shortest_result and self.shortest_result.success) or self.active_step)

        for seg_id, edge in self.network.edges.items():
            if edge.u not in self.disp_coords or edge.v not in self.disp_coords:
                continue
            (x1, y1), (x2, y2) = self.disp_coords[edge.u], self.disp_coords[edge.v]
            base_w, casing_w = (4.2, 6.6) if edge.road_type == "Highway" else ((3.2, 5.2) if edge.road_type in ("Arterial", "Ring Road") else (2.0, 3.8))
            if has_route:
                self.ax.plot([x1, x2], [y1, y2], color="#919E94", linewidth=max(1.2, base_w * 0.65), solid_capstyle="round", alpha=0.25, zorder=2)
            else:
                self.ax.plot([x1, x2], [y1, y2], color=COLOR_ROAD_CASING, linewidth=casing_w, solid_capstyle="round", zorder=2)
                risk = self.segment_risks.get(seg_id, edge.risk_score)
                col = COLOR_ROAD_DANGER if risk >= 0.68 else (COLOR_ROAD_CAUTION if risk >= 0.35 else COLOR_ROAD_SAFE)
                self.ax.plot([x1, x2], [y1, y2], color=col, linewidth=base_w, solid_capstyle="round", alpha=0.92, zorder=3)

        if self.safest_result and self.safest_result.success and len(self.safest_result.path) > 1:
            xs = [self.disp_coords[n][0] for n in self.safest_result.path if n in self.disp_coords]
            ys = [self.disp_coords[n][1] for n in self.safest_result.path if n in self.disp_coords]
            self.ax.plot(xs, ys, color=COLOR_SAFEST_GLOW, linewidth=9.0, alpha=0.75, solid_capstyle="round", zorder=5)
            self.ax.plot(xs, ys, color=COLOR_SAFEST_CORE, linewidth=4.4, solid_capstyle="round", label=f"Safest Route ({self.safest_result.total_distance_km} km)", zorder=6)

        if self.shortest_result and self.shortest_result.success and len(self.shortest_result.path) > 1:
            xs = [self.disp_coords[n][0] for n in self.shortest_result.path if n in self.disp_coords]
            ys = [self.disp_coords[n][1] for n in self.shortest_result.path if n in self.disp_coords]
            self.ax.plot(xs, ys, color=COLOR_SHORTEST_CORE, linewidth=3.0, linestyle="--", alpha=0.92, label=f"Shortest Path ({self.shortest_result.total_distance_km} km)", zorder=7)

        if self.active_step:
            cxs = [self.disp_coords[n][0] for n in self.active_step.closed_set if n in self.disp_coords]
            cys = [self.disp_coords[n][1] for n in self.active_step.closed_set if n in self.disp_coords]
            if cxs:
                self.ax.scatter(cxs, cys, s=80, color="#95A5A6", alpha=0.6, zorder=8, label="Checked Intersections")
            oxs = [self.disp_coords[i[0]][0] for i in self.active_step.open_set if i[0] in self.disp_coords]
            oys = [self.disp_coords[i[0]][1] for i in self.active_step.open_set if i[0] in self.disp_coords]
            if oxs:
                self.ax.scatter(oxs, oys, s=90, color="#F39C12", edgecolors=COLOR_TEXT, linewidth=1.2, zorder=9, label="Next Roads in Line")
            if self.active_step.current_node in self.disp_coords:
                cx, cy = self.disp_coords[self.active_step.current_node]
                self.ax.scatter([cx], [cy], s=190, color="#E74C3C", edgecolors="#FFFFFF", linewidth=2.5, zorder=11, label="Active Intersection")
            if len(self.active_step.current_path) > 1:
                pxs = [self.disp_coords[n][0] for n in self.active_step.current_path if n in self.disp_coords]
                pys = [self.disp_coords[n][1] for n in self.active_step.current_path if n in self.disp_coords]
                self.ax.plot(pxs, pys, color="#E74C3C", linewidth=3.4, zorder=10)

        mxs = [self.disp_coords[l["node_id"]][0] for l in self.locations_dict.values() if not l.get("major", False)]
        mys = [self.disp_coords[l["node_id"]][1] for l in self.locations_dict.values() if not l.get("major", False)]
        if mxs:
            self.ax.scatter(mxs, mys, s=24, color="#FFFFFF", edgecolors=COLOR_TEXT, linewidth=0.8, zorder=4)

        label_specs = {
            "N41": ((18, 0), "left", "center"), "N40": ((16, 0), "left", "center"), "N38": ((16, 0), "left", "center"),
            "N37": ((14, 0), "left", "center"), "N36": ((14, 4), "left", "bottom"), "N19": ((14, -6), "left", "top"),
            "N20": ((14, 0), "left", "center"), "N18": ((0, -14), "center", "top"), "N17": ((-12, -12), "right", "top"),
            "N31": ((14, -8), "left", "top"), "N01": ((0, 12), "center", "bottom"), "N02": ((14, 0), "left", "center"),
            "N07": ((14, 10), "left", "bottom"), "N08": ((14, 0), "left", "center"), "N09": ((14, 6), "left", "bottom"),
            "N10": ((16, 0), "left", "center"), "N13": ((-14, -10), "right", "top"), "N15": ((-14, 10), "right", "bottom"),
            "N16": ((-10, -12), "right", "top"), "N42": ((-14, 8), "right", "bottom"), "N27": ((12, 6), "left", "bottom"),
        }

        for loc in self.locations_dict.values():
            if not loc.get("major", False):
                continue
            nid = loc["node_id"]
            cx, cy = self.disp_coords[nid]
            offset, ha, va = label_specs.get(nid, ((10, 4), "left", "bottom"))

            if nid == active_start:
                self.ax.scatter([cx], [cy], s=260, color="#2E7D5E", alpha=0.22, edgecolors="none", zorder=10)
                self.ax.scatter([cx], [cy], s=110, color="#2E7D5E", edgecolors="#FFFFFF", linewidth=2.0, zorder=12)
            elif nid == active_dest:
                self.ax.scatter([cx], [cy], s=260, color="#B84F44", alpha=0.22, edgecolors="none", zorder=10)
                self.ax.scatter([cx], [cy], s=110, color="#B84F44", edgecolors="#FFFFFF", linewidth=2.0, zorder=12)
            else:
                self.ax.scatter([cx], [cy], s=65, color=COLOR_SAGE_DARK, edgecolors="#FFFFFF", linewidth=1.4, zorder=11)

            raw_name = loc["name"]
            short_name = "Air University (AUMC)" if ("Air University" in raw_name or nid == "N41") else (
                "BZU Main Gate" if ("BZU" in raw_name or nid == "N10") else (
                    "Cantt Station" if ("Cantt Station" in raw_name or nid == "N13") else (
                        raw_name.replace("Chowk", "").replace("Junction", "").replace("Interchange", "").strip()
                    )
                )
            )
            self.ax.annotate(short_name, (cx, cy), xytext=offset, textcoords="offset points", ha=ha, va=va, fontsize=8.0, fontweight="bold", color="#26322C", path_effects=text_halo, zorder=13)

        self.ax.grid(True, linestyle=":", linewidth=0.6, color="#E5E7EB", alpha=0.85, zorder=0)
        self.ax.set_xlim(self.current_xlim)
        self.ax.set_ylim(self.current_ylim)
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        for s in self.ax.spines.values():
            s.set_visible(False)

        if self.shortest_result or self.safest_result or self.active_step or self.show_heatmap:
            leg = self.ax.legend(loc="upper left", frameon=True, facecolor=COLOR_CARD, edgecolor=COLOR_BORDER, fontsize=8.5, framealpha=0.96)
            leg.set_zorder(20)

        self.hover_annotation = self.ax.annotate(
            "", xy=(0, 0), xytext=(14, 14), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#FFFFFF", edgecolor=COLOR_SAGE_DARK, linewidth=1.4, alpha=0.98),
            fontsize=8.5, fontweight="bold", color=COLOR_TEXT, zorder=25,
        )
        self.hover_annotation.set_visible(False)
        self.canvas.draw_idle()

    def add_location_node(self, loc: dict):
        nid = loc["node_id"]
        self.locations_dict[nid] = loc
        self.disp_coords[nid] = self._project_display(float(loc["latitude"]), float(loc["longitude"]))
        self.draw_map()

    def set_view_bounds(self, xlim: tuple[float, float], ylim: tuple[float, float]):
        self.current_xlim, self.current_ylim = xlim, ylim
        self.ax.set_xlim(xlim)
        self.ax.set_ylim(ylim)
        self.canvas.draw_idle()

    def _find_nearest_node(self, x: float, y: float, max_dist: float = 4.2) -> str | None:
        best_nid, best_d = None, float("inf")
        for nid, (nx, ny) in self.disp_coords.items():
            d = ((x - nx) ** 2 + (y - ny) ** 2) ** 0.5
            if d < best_d:
                best_d, best_nid = d, nid
        return best_nid if best_d <= max_dist else None

    def _on_canvas_click(self, event):
        if event.inaxes == self.ax and event.xdata is not None and self.on_node_clicked_callback:
            nid = self._find_nearest_node(event.xdata, event.ydata, max_dist=4.5)
            action = "start" if event.button == 1 else ("dest" if event.button == 3 else None)
            if nid and action:
                self.on_node_clicked_callback(nid, action)

    def _on_canvas_hover(self, event):
        if not self.hover_annotation:
            return
        if event.inaxes != self.ax or event.xdata is None:
            if self.hover_annotation.get_visible():
                self.hover_annotation.set_visible(False)
                self.canvas.draw_idle()
            return
        nid = self._find_nearest_node(event.xdata, event.ydata, max_dist=3.5)
        if nid:
            edges = self.network.adjacency.get(nid, {})
            risks = [self.segment_risks.get(seg, 0.0) for seg in edges.values()]
            avg_r = (sum(risks) / len(risks)) if risks else 0.0
            status = "Danger Zone (Accident Hotspot)" if avg_r >= 0.68 else ("Caution Corridor" if avg_r >= 0.35 else "Safe Transit Node")
            self.hover_annotation.xy = self.disp_coords[nid]
            self.hover_annotation.set_text(f"{self.locations_dict.get(nid, {}).get('name', nid)} [{nid}]\n{len(edges)} Corridors • {status}\nLeft-Click: START | Right-Click: GOAL")
            self.hover_annotation.set_visible(True)
            self.canvas.draw_idle()
        elif self.hover_annotation.get_visible():
            self.hover_annotation.set_visible(False)
            self.canvas.draw_idle()

    def _on_canvas_leave(self, event):
        if self.hover_annotation and self.hover_annotation.get_visible():
            self.hover_annotation.set_visible(False)
            self.canvas.draw_idle()
