import tkinter as tk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui.theme import (
    COLOR_PANEL, COLOR_SAGE_DARK, COLOR_LOW_RISK, COLOR_MED_RISK, COLOR_HIGH_RISK,
    make_card, make_label, make_kpi_strip,
    plot_confusion_matrix, plot_feature_importances,
)


class SafetyCausesTab(ctk.CTkFrame):
    """Sub-tab 1: ML model accuracies, feature importance & confusion matrix charts, and commuter tips."""

    def __init__(self, parent, classifier_pipeline):
        super().__init__(parent, fg_color="transparent")
        m = classifier_pipeline.metrics

        make_kpi_strip(self, [
            ("dt", "Decision Tree (Primary)", f"{m.get('dt_accuracy', 0.625)*100:.1f}%", COLOR_LOW_RISK),
            ("lr", "Logistic Regression", f"{m.get('lr_accuracy', 0.600)*100:.1f}%", COLOR_SAGE_DARK),
            ("rf", "Random Forest", f"{m.get('rf_accuracy', 0.625)*100:.1f}%", COLOR_SAGE_DARK),
            ("cor", "Top Danger Corridor", "Bahawalpur Road", COLOR_HIGH_RISK),
            ("hrs", "Peak Danger Hours", "10 PM – 2 AM", COLOR_MED_RISK),
        ], single_box=False)

        _, charts_in = make_card(self, panel=True, pad=(8, 8), fill=tk.BOTH, expand=True, pady=(0, 8))
        fig = Figure(figsize=(9, 3.6), dpi=100, facecolor=COLOR_PANEL)
        ax1, ax2 = fig.add_subplot(121), fig.add_subplot(122)
        fig.subplots_adjust(left=0.23, right=0.96, wspace=0.35, top=0.88, bottom=0.16)
        if "feature_importances" in m:
            plot_feature_importances(m["feature_importances"], ax=ax1)
        if "confusion_matrix" in m and "classes" in m:
            plot_confusion_matrix(m["confusion_matrix"], m["classes"], ax=ax2)

        canvas = FigureCanvasTkAgg(fig, master=charts_in)
        canvas.get_tk_widget().configure(highlightthickness=0, bg=COLOR_PANEL)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.draw()

        advice = ctk.CTkFrame(self, fg_color="transparent")
        advice.pack(fill=tk.X)
        for idx, (title, desc) in enumerate([
            ("Bahawalpur Road", "Heavy trucks at night. Use the Southern Bypass link when commuting south."),
            ("BCG & Nag Shah", "Busy roundabouts with merging freight. Exercise caution during rush hours."),
            ("Bosan Rd & BZU", "Watch for unsignalized U-turns near Gulgasht and Chungi No. 9."),
        ]):
            _, tip_in = make_card(advice, panel=True, pad=(12, 10), side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 0 if idx == 2 else 8))
            make_label(tip_in, title, "bold").pack(anchor=tk.W)
            make_label(tip_in, desc, "small", wraplength=340, justify=tk.LEFT).pack(anchor=tk.W, pady=(2, 0))
