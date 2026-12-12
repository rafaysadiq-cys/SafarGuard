import tkinter as tk
import customtkinter as ctk

from gui.theme import (
    COLOR_TEXT, COLOR_MUTED, COLOR_SAGE_DARK, COLOR_LOW_RISK, COLOR_MED_RISK, COLOR_HIGH_RISK,
    make_card, make_label, make_button, make_dropdown,
)


class SimulatorTab(ctk.CTkFrame):
    """Sub-tab 3: Interactive What-If road risk simulator with presets and 3-model consensus."""

    def __init__(self, parent, classifier_pipeline):
        super().__init__(parent, fg_color="transparent")
        self.pipeline = classifier_pipeline
        self._build_widgets()

    def _build_widgets(self):
        col_ctrl, ctrl_in = make_card(self, panel=True, pad=(14, 14), side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        col_ctrl.configure(width=420)
        col_ctrl.pack_propagate(False)
        make_label(ctrl_in, "What-If Risk Simulator", "heading").pack(anchor=tk.W, pady=(0, 8))

        prow = ctk.CTkFrame(ctrl_in, fg_color="transparent")
        prow.pack(fill=tk.X, pady=(0, 12))
        for idx, (lbl, k) in enumerate([("Safe Street", "safe"), ("Moderate", "moderate"), ("Danger Hotspot", "danger")]):
            make_button(prow, lbl, lambda key=k: self._apply_sim_preset(key)).pack(
                side=tk.LEFT, fill=tk.X, expand=True, padx=(0 if idx == 0 else 3, 0 if idx == 2 else 3)
            )

        gf = ctk.CTkFrame(ctrl_in, fg_color="transparent")
        gf.pack(fill=tk.X)
        gf.columnconfigure(0, weight=1)
        gf.columnconfigure(1, weight=1)
        fields = [
            ("road_type", "Road Type", ["Highway", "Arterial", "Local", "Ring Road"], "Highway"),
            ("surface", "Asphalt Surface", ["Good", "Fair", "Broken / Potholed"], "Broken / Potholed"),
            ("speed", "Speed Limit (km/h)", ["30", "40", "50", "60", "70", "80", "100"], "70"),
            ("lanes", "Lanes", ["1", "2", "3", "4"], "2"),
            ("traffic", "Traffic Volume", ["Low", "Medium", "High"], "High"),
            ("lighting", "Street Lighting", ["Good", "Poor", "None"], "None"),
            ("cuts", "Median Cuts", ["0", "1", "2", "3", "4", "5", "6"], "4"),
            ("time", "Time Window", ["morning", "afternoon", "evening", "night"], "night"),
        ]
        self._sim_inputs = {}
        for idx, (k, t, vals, d) in enumerate(fields):
            cell = ctk.CTkFrame(gf, fg_color="transparent")
            cell.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=6)
            make_label(cell, t, "small").pack(anchor=tk.W)
            cb = make_dropdown(cell, vals, d, lambda _: self._evaluate_simulated_road())
            cb.pack(fill=tk.X, pady=(3, 0))
            self._sim_inputs[k] = cb

        col_res = ctk.CTkFrame(self, fg_color="transparent")
        col_res.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        _, v_in = make_card(col_res, panel=True, pad=(14, 12), fill=tk.X, pady=(0, 10))
        self.lbl_sim_verdict = make_label(v_in, "HIGH DANGER ACCIDENT HOTSPOT", "title", COLOR_HIGH_RISK)
        self.lbl_sim_verdict.pack(anchor=tk.W)
        self.lbl_sim_sub = make_label(v_in, "", "body", COLOR_MUTED, wraplength=640, justify=tk.LEFT)
        self.lbl_sim_sub.pack(anchor=tk.W, pady=(2, 0))

        make_label(col_res, "Multi-Model Consensus & Class Probabilities", "heading").pack(anchor=tk.W, pady=(2, 6))
        mrow = ctk.CTkFrame(col_res, fg_color="transparent")
        mrow.pack(fill=tk.X, pady=(0, 12))
        self._model_cards = {}
        for idx, (mk, mt, mc) in enumerate([("dt", "Decision Tree (Primary)", COLOR_SAGE_DARK), ("lr", "Logistic Regression", COLOR_TEXT), ("rf", "Random Forest", COLOR_TEXT)]):
            _, ci = make_card(mrow, panel=True, pad=(12, 10), side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 0 if idx == 2 else 8))
            make_label(ci, mt, "bold", mc).pack(anchor=tk.W)
            pred, prob = make_label(ci, "—", "heading", COLOR_HIGH_RISK), make_label(ci, "—", "small")
            pred.pack(anchor=tk.W, pady=2)
            prob.pack(anchor=tk.W)
            self._model_cards[mk] = (pred, prob)

        make_label(col_res, "Detected Collision Triggers & Recommendations", "heading").pack(anchor=tk.W, pady=(2, 6))
        _, haz_in = make_card(col_res, panel=True, pad=(14, 12), fill=tk.BOTH, expand=True)
        self.lbl_hazards = make_label(haz_in, "—", "body", COLOR_TEXT, justify=tk.LEFT, wraplength=640)
        self.lbl_hazards.pack(anchor=tk.W)
        self.after(300, self._evaluate_simulated_road)

    def _apply_sim_preset(self, preset: str):
        vals = {
            "safe": ("Local", "Good", "40", "2", "Low", "Good", "0", "afternoon"),
            "moderate": ("Arterial", "Fair", "60", "2", "Medium", "Poor", "2", "evening"),
            "danger": ("Highway", "Broken / Potholed", "70", "2", "High", "None", "4", "night"),
        }.get(preset)
        if vals:
            for cb, v in zip(self._sim_inputs.values(), vals):
                cb.set(v)
            self._evaluate_simulated_road()

    def _evaluate_simulated_road(self):
        attrs = {
            "road_type": self._sim_inputs["road_type"].get(),
            "surface_condition": self._sim_inputs["surface"].get(),
            "speed_limit": int(self._sim_inputs["speed"].get()),
            "lanes": int(self._sim_inputs["lanes"].get()),
            "traffic_density": self._sim_inputs["traffic"].get(),
            "lighting": self._sim_inputs["lighting"].get(),
            "junction_count": int(self._sim_inputs["cuts"].get()),
            "time_period": self._sim_inputs["time"].get(),
        }
        res = self.pipeline.predict_single_scenario(attrs)
        v_map = {
            "High": ("HIGH DANGER ACCIDENT HOTSPOT", COLOR_HIGH_RISK, "Decision Tree flags high crash probability. SafarGuard will penalize and route around this road."),
            "Medium": ("MODERATE CAUTION ZONE", COLOR_MED_RISK, "Elevated risk corridor. Exercise caution when merging or traveling during peak hours."),
            "Low": ("SAFE ROAD CORRIDOR", COLOR_LOW_RISK, "Low accident propensity. Ideal for primary transit and safe student commuting."),
        }
        vt, vc, vs = v_map.get(res["dt_prediction"], v_map["Low"])
        self.lbl_sim_verdict.configure(text=vt, text_color=vc)
        self.lbl_sim_sub.configure(text=vs)

        ccols = {"High": COLOR_HIGH_RISK, "Medium": COLOR_MED_RISK, "Low": COLOR_LOW_RISK}
        for mk in ("dt", "lr", "rf"):
            cat, probs = res[f"{mk}_prediction"], res[f"{mk}_probabilities"]
            p_lbl, pr_lbl = self._model_cards[mk]
            p_lbl.configure(text=f"{cat} Risk", text_color=ccols.get(cat, COLOR_TEXT))
            pr_lbl.configure(text=f"Low: {probs.get('Low', 0)*100:.0f}% | Med: {probs.get('Medium', 0)*100:.0f}% | High: {probs.get('High', 0)*100:.0f}%")

        flags = res.get("hazard_flags", [])
        self.lbl_hazards.configure(
            text="Identified Road Hazards in this Scenario:\n" + "\n".join(f"• {f}" for f in flags)
            if flags else "Excellent Road Safety Profile: Street lighting active, zero median cuts, smooth asphalt surface."
        )
