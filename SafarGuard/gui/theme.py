import ctypes
import os
import tkinter as tk
import customtkinter as ctk
import numpy as np
import matplotlib.pyplot as plt

# Clean White & Solid Pastel Theme
COLOR_BG = "#FFFFFF"
COLOR_CARD = "#FFFFFF"
COLOR_PANEL = "#F4F6F8"
COLOR_SAGE_DARK = "#6C9BD2"      # Solid pastel blue (primary buttons & active tabs)
COLOR_SAGE_HOVER = "#5887C0"     # Hover pastel blue
COLOR_SAGE_MID = "#CBD5E1"       # Clean gray scrollbar
COLOR_SAGE_SOFT = "#EBF2FA"      # Soft pastel highlight
COLOR_BORDER = "#D1D5DB"         # Crisp gray lines & borders
COLOR_TEXT = "#1F2937"           # Dark charcoal text
COLOR_MUTED = "#6B7280"          # Muted gray text
COLOR_WHITE = "#FFFFFF"

# Semantic Pastel Accents
COLOR_LOW_RISK = "#5FA87D"
COLOR_MED_RISK = "#D99B43"
COLOR_HIGH_RISK = "#D66868"
COLOR_SHORTEST = "#5C80BC"
COLOR_SAFEST = "#4C9A70"

# Typography
FONT_FAMILY = "Segoe UI"
FONTS = {
    "title": (FONT_FAMILY, 16, "bold"),
    "subtitle": (FONT_FAMILY, 11),
    "heading": (FONT_FAMILY, 13, "bold"),
    "bold": (FONT_FAMILY, 11, "bold"),
    "body": (FONT_FAMILY, 11),
    "small": (FONT_FAMILY, 10),
    "mono": ("Consolas", 11),
}
FONT_TITLE = FONTS["title"]
FONT_SUBTITLE = FONTS["subtitle"]
FONT_HEADING = FONTS["heading"]
FONT_BODY = FONTS["body"]
FONT_BODY_BOLD = FONTS["bold"]
FONT_SMALL = FONTS["small"]
FONT_MONO = FONTS["mono"]


def enable_high_dpi():
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def init_ctk_theme():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("green")


# --- Universal Modular UI Components ---

def make_card(parent, panel: bool = False, pad: tuple[int, int] = (14, 12), **pack_kw):
    """Create a rounded Sage card/panel and return (outer_frame, inner_frame)."""
    outer = ctk.CTkFrame(
        parent,
        fg_color=COLOR_PANEL if panel else COLOR_CARD,
        corner_radius=10 if panel else 12,
        border_width=1,
        border_color=COLOR_BORDER,
    )
    if pack_kw:
        outer.pack(**pack_kw)
    inner = ctk.CTkFrame(outer, fg_color="transparent")
    inner.pack(fill=tk.BOTH, expand=True, padx=pad[0], pady=pad[1])
    return outer, inner


def make_label(parent, text: str = "", role: str = "body", color: str | None = None, **kw):
    """Create a themed CTkLabel using semantic typography roles."""
    default_color = COLOR_MUTED if role in ("subtitle", "small") else COLOR_TEXT
    return ctk.CTkLabel(
        parent,
        text=text,
        font=FONTS.get(role, FONT_BODY),
        text_color=color or default_color,
        **kw,
    )


def make_button(parent, text: str, command=None, primary: bool = False, **kw):
    """Create a themed primary (sage) or secondary (panel) rounded button."""
    if primary:
        defaults = dict(
            fg_color=COLOR_SAGE_DARK,
            hover_color=COLOR_SAGE_HOVER,
            text_color=COLOR_WHITE,
            font=FONT_BODY_BOLD,
            corner_radius=8,
            height=34,
        )
    else:
        defaults = dict(
            fg_color=COLOR_PANEL,
            hover_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            border_width=1,
            border_color=COLOR_BORDER,
            font=FONT_BODY,
            corner_radius=8,
            height=32,
        )
    defaults.update(kw)
    return ctk.CTkButton(parent, text=text, command=command, **defaults)


class CustomDropdown(ctk.CTkFrame):
    """Universal sleek rounded dropdown used across the entire application."""

    def __init__(self, parent, values: list[str], default: str | None = None, command=None, height: int = 34, **kw):
        super().__init__(
            parent,
            fg_color=COLOR_WHITE,
            corner_radius=8,
            border_width=1,
            border_color="#B0B8C4",
            height=height,
        )
        self.pack_propagate(False)
        self._values = list(values)
        self._command = command
        self._value = default if default is not None else (self._values[0] if self._values else "")
        self._popup = None

        self._btn = ctk.CTkButton(
            self,
            text=self._value,
            anchor="w",
            fg_color="transparent",
            hover_color=COLOR_PANEL,
            text_color=COLOR_TEXT,
            font=FONT_BODY,
            corner_radius=6,
            height=height - 4,
            command=self._toggle_popup,
        )
        self._btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 2), pady=2)

        self._arrow = ctk.CTkButton(
            self,
            text="▾",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLOR_SAGE_DARK,
            fg_color=COLOR_SAGE_SOFT,
            hover_color="#DCE7F5",
            corner_radius=6,
            width=28,
            height=height - 8,
            command=self._toggle_popup,
        )
        self._arrow.pack(side=tk.RIGHT, padx=(0, 4), pady=4)

    def get(self) -> str:
        return self._value

    def set(self, value: str):
        self._value = value
        self._btn.configure(text=value)

    def set_values(self, values: list[str]):
        self._values = list(values)
        if self._value not in self._values and self._values:
            self.set(self._values[0])

    def _close_popup(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        self._popup = None

    def _select(self, value: str):
        self.set(value)
        self._close_popup()
        if self._command:
            self._command(value)

    def _toggle_popup(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._close_popup()
            return

        scale = self._get_widget_scaling() if hasattr(self, "_get_widget_scaling") else 1.0
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 2
        w = max(int(round(self.winfo_width() / max(scale, 0.5))), 140)
        row_h = 30
        list_h = min(len(self._values) * row_h + 10, 240)

        popup = ctk.CTkToplevel(self)
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        popup.geometry(f"{w}x{list_h}+{x}+{y}")
        popup.configure(fg_color=COLOR_BORDER)
        self._popup = popup

        is_scrollable = len(self._values) > 7
        box = ctk.CTkScrollableFrame(
            popup,
            fg_color=COLOR_WHITE,
            corner_radius=8,
            scrollbar_button_color=COLOR_SAGE_MID,
            scrollbar_button_hover_color=COLOR_SAGE_DARK,
        ) if is_scrollable else ctk.CTkFrame(popup, fg_color=COLOR_WHITE, corner_radius=8)
        box.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self._hl_idx = self._values.index(self._value) if self._value in self._values else 0
        self._option_btns = []

        def _scroll_wheel(event):
            if is_scrollable and hasattr(box, "_parent_canvas"):
                delta = event.delta
                step = -1 if delta > 0 else 1
                if abs(delta) >= 120:
                    step = int(-1 * (delta / 120))
                box._parent_canvas.yview_scroll(step, "units")
                return "break"

        def _highlight(idx: int):
            if not self._option_btns:
                return
            self._hl_idx = max(0, min(idx, len(self._option_btns) - 1))
            for i, btn in enumerate(self._option_btns):
                active = (i == self._hl_idx)
                btn.configure(
                    fg_color=COLOR_SAGE_SOFT if active else "transparent",
                    text_color=COLOR_SAGE_DARK if active else COLOR_TEXT,
                    font=FONT_BODY_BOLD if active else FONT_BODY,
                )
            if is_scrollable and hasattr(box, "_parent_canvas") and len(self._option_btns) > 1:
                frac = self._hl_idx / max(len(self._option_btns) - 1, 1)
                box._parent_canvas.yview_moveto(max(0.0, min(1.0, frac - 0.25)))

        def _on_key(event):
            if event.keysym == "Down":
                _highlight(self._hl_idx + 1)
                return "break"
            if event.keysym == "Up":
                _highlight(self._hl_idx - 1)
                return "break"
            if event.keysym in ("Return", "KP_Enter"):
                self._select(self._values[self._hl_idx])
                return "break"
            if event.keysym == "Escape":
                self._close_popup()
                return "break"

        for i, val in enumerate(self._values):
            is_cur = (i == self._hl_idx)
            btn = ctk.CTkButton(
                box,
                text=val,
                anchor="w",
                fg_color=COLOR_SAGE_SOFT if is_cur else "transparent",
                hover_color=COLOR_PANEL,
                text_color=COLOR_SAGE_DARK if is_cur else COLOR_TEXT,
                font=FONT_BODY_BOLD if is_cur else FONT_BODY,
                corner_radius=6,
                height=row_h - 2,
                command=lambda v=val: self._select(v),
            )
            btn.pack(fill=tk.X, padx=4, pady=1)
            btn.bind("<MouseWheel>", _scroll_wheel)
            self._option_btns.append(btn)

        popup.bind("<MouseWheel>", _scroll_wheel)
        box.bind("<MouseWheel>", _scroll_wheel)
        popup.bind("<KeyPress>", _on_key)
        popup.bind("<FocusOut>", lambda _e: self.after(120, self._check_focus_close))
        popup.focus_set()

    def _check_focus_close(self):
        if self._popup is None or not self._popup.winfo_exists():
            return
        try:
            focused = self._popup.focus_get()
            if focused is None or (focused != self._popup and str(self._popup) not in str(focused)):
                self._close_popup()
        except Exception:
            self._close_popup()


def make_dropdown(parent, values: list[str], default: str | None = None, command=None, **kw):
    """Create the universal CustomDropdown used across all tabs."""
    return CustomDropdown(parent, values=values, default=default, command=command, **kw)


class UnderlineTabs(ctk.CTkFrame):
    """Clean modern underline tab switcher (blue underline on active tab, gray baseline)."""

    def __init__(self, parent, values: list[str], default: str | None = None, command=None, height: int = 34, **kw):
        super().__init__(parent, fg_color="transparent")
        self._values = list(values)
        self._command = command
        self._value = default if default is not None else (self._values[0] if self._values else "")
        self._items: dict[str, tuple[ctk.CTkButton, ctk.CTkFrame]] = {}

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill=tk.X)

        for idx, val in enumerate(self._values):
            col = ctk.CTkFrame(row, width=10, fg_color="transparent")
            col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0 if idx == 0 else 4, 0))

            btn = ctk.CTkButton(
                col,
                text=val,
                width=10,
                fg_color="transparent",
                hover_color=COLOR_PANEL,
                text_color=COLOR_MUTED,
                font=FONT_BODY_BOLD,
                corner_radius=6,
                height=height - 4,
                command=lambda v=val: self._on_click(v),
            )
            btn.pack(fill=tk.X)

            bar = ctk.CTkFrame(col, width=10, height=3, fg_color="transparent", corner_radius=2)
            bar.pack(fill=tk.X, pady=(2, 0))
            self._items[val] = (btn, bar)

        baseline = ctk.CTkFrame(self, width=10, height=1, fg_color=COLOR_BORDER, corner_radius=0)
        baseline.pack(fill=tk.X)
        self.set(self._value)

    def get(self) -> str:
        return self._value

    def set(self, value: str):
        self._value = value
        for val, (btn, bar) in self._items.items():
            active = (val == value)
            btn.configure(
                text_color=COLOR_SAGE_DARK if active else COLOR_MUTED,
                font=FONT_BODY_BOLD if active else FONT_BODY,
            )
            bar.configure(fg_color=COLOR_SAGE_DARK if active else "transparent")

    def _on_click(self, value: str):
        self.set(value)
        if self._command:
            self._command(value)


def make_segmented(parent, values: list[str], default: str | None = None, command=None, bg: str = COLOR_PANEL, **kw):
    """Create a clean underline tab switcher."""
    return UnderlineTabs(parent, values=values, default=default, command=command, **kw)


def make_slider(parent, from_: float, to: float, steps: int, value: float, command=None):
    """Create a themed Sage slider."""
    s = ctk.CTkSlider(
        parent,
        from_=from_,
        to=to,
        number_of_steps=steps,
        command=command,
        fg_color=COLOR_BORDER,
        progress_color=COLOR_SAGE_DARK,
        button_color=COLOR_SAGE_DARK,
        button_hover_color=COLOR_SAGE_HOVER,
        height=16,
    )
    s.set(value)
    return s


def make_kpi_strip(parent, specs: list[tuple[str, str, str, str]], single_box: bool = True):
    """
    Build a horizontal KPI strip from [(key, title, value, color), ...].
    Returns dict {key: value_label}.
    """
    labels = {}
    if single_box:
        _, inner = make_card(parent, panel=True, pad=(10, 8), fill=tk.X, pady=(0, 6))
        for idx, (key, title, val, color) in enumerate(specs):
            col = ctk.CTkFrame(inner, fg_color="transparent")
            col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if idx == 0 else 6, 0))
            make_label(col, title, "small").pack(anchor=tk.W)
            lbl = make_label(col, val, "bold", color)
            lbl.pack(anchor=tk.W)
            labels[key] = lbl
    else:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill=tk.X, pady=(0, 8))
        for idx, (key, title, val, color) in enumerate(specs):
            _, inner = make_card(
                row, panel=True, pad=(12, 8),
                side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 0 if idx == len(specs) - 1 else 6)
            )
            make_label(inner, title, "small").pack(anchor=tk.W)
            lbl = make_label(inner, val, "heading", color)
            lbl.pack(anchor=tk.W, pady=(2, 0))
            labels[key] = lbl
    return labels


# --- Chart & Animation Helpers ---

HUMAN_FEATURE_NAMES = {
    "num__junction_count": "Frequent Cuts & U-turns",
    "num__speed_limit": "High Speed (>60 km/h)",
    "cat__lighting_None": "Unlit Roads (Darkness)",
    "cat__lighting_Poor": "Dim Street Lighting",
    "cat__surface_condition_Poor": "Potholed / Bad Asphalt",
    "cat__traffic_density_High": "Heavy Traffic Density",
    "cat__time_period_night": "Late Night Travel",
    "cat__time_period_evening": "Evening Rush (6 PM)",
    "cat__road_type_Highway": "Highway Truck Corridors",
}


def plot_feature_importances(importances: list[tuple[str, float]], ax=None):
    if ax is None:
        _, ax = plt.subplots(figsize=(5.5, 3.5), facecolor=COLOR_CARD)
    ax.set_facecolor(COLOR_CARD)
    top = importances[:6]
    names = [HUMAN_FEATURE_NAMES.get(k, k.replace("cat__", "").replace("num__", "").replace("_", " ").title()) for k, _ in top][::-1]
    values = [v for _, v in top][::-1]
    y_pos = np.arange(len(names))
    ax.barh(y_pos, values, color=COLOR_SAGE_DARK, edgecolor=COLOR_BORDER, height=0.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, color=COLOR_TEXT, fontsize=8)
    ax.set_xlabel("Impact on Accident Likelihood", color=COLOR_MUTED, fontsize=8.5)
    ax.set_title("Top Causes of Accidents in Multan", color=COLOR_TEXT, fontsize=10.5, fontweight="bold", pad=8)
    ax.grid(axis="x", color=COLOR_BORDER, linestyle=":", alpha=0.7)
    for spine in ax.spines.values():
        spine.set_color(COLOR_BORDER)
    return ax


def plot_confusion_matrix(cm_data: list[list[int]], classes: list[str], ax=None):
    if ax is None:
        _, ax = plt.subplots(figsize=(4.5, 3.5), facecolor=COLOR_CARD)
    ax.set_facecolor(COLOR_CARD)
    cm = np.array(cm_data)
    ax.imshow(cm, interpolation="nearest", cmap=plt.cm.YlGn, vmin=0)
    ax.set_title("AI Classification Accuracy", color=COLOR_TEXT, fontsize=10.5, fontweight="bold", pad=8)
    ticks = np.arange(3)
    labels = ["Safe Road", "Caution Zone", "High Danger"]
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, color=COLOR_TEXT, fontsize=8.5)
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels, color=COLOR_TEXT, fontsize=8.5)
    thresh = cm.max() / 2.0 if cm.max() > 0 else 1
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, f"{cm[i, j]}", ha="center", va="center", color="white" if cm[i, j] > thresh else COLOR_TEXT, fontweight="bold", fontsize=10)
    ax.set_ylabel("Actual Road Condition", color=COLOR_MUTED, fontsize=8.5)
    ax.set_xlabel("AI Predicted Condition", color=COLOR_MUTED, fontsize=8.5)
    for spine in ax.spines.values():
        spine.set_color(COLOR_BORDER)
    return ax


class AlgorithmPlayerController:
    def __init__(self, steps: list):
        self.steps = steps
        self.total_steps = len(steps)
        self.current_idx = 0
        self.is_playing = False
        self.delay_ms = 350

    def get_current_step(self):
        return self.steps[self.current_idx] if 0 <= self.current_idx < self.total_steps else None

    def step_forward(self):
        if self.current_idx < self.total_steps - 1:
            self.current_idx += 1
        return self.get_current_step()

    def step_backward(self):
        if self.current_idx > 0:
            self.current_idx -= 1
        return self.get_current_step()

    def reset(self):
        self.current_idx = 0
        self.is_playing = False
        return self.get_current_step()

    def set_speed_fps(self, fps: float):
        self.delay_ms = int(1000.0 / max(0.5, min(fps, 20.0)))
