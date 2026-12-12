import tkinter as tk


class SplashScreen:
    """Full-screen pure white splash screen with a centered spinning circle and loading line."""

    def __init__(self, base_dir: str = ""):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#FFFFFF")

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{sw}x{sh}+0+0")

        center = tk.Frame(self.root, bg="#FFFFFF")
        center.place(relx=0.5, rely=0.5, anchor="center")

        # Spinning circle
        self._spin_size = 64
        self._angle = 90
        self.spinner = tk.Canvas(
            center, width=self._spin_size, height=self._spin_size,
            bg="#FFFFFF", highlightthickness=0, bd=0,
        )
        self.spinner.pack(pady=(0, 28))
        pad = 6
        self.spinner.create_oval(
            pad, pad, self._spin_size - pad, self._spin_size - pad,
            outline="#E5E7EB", width=5,
        )
        self._arc = self.spinner.create_arc(
            pad, pad, self._spin_size - pad, self._spin_size - pad,
            start=self._angle, extent=105, style=tk.ARC,
            outline="#6C9BD2", width=5,
        )

        # Loading line below the circle
        self._bar_width = 280
        self._bar_height = 5
        self.bar = tk.Canvas(
            center, width=self._bar_width, height=self._bar_height,
            bg="#E5E7EB", highlightthickness=0, bd=0,
        )
        self.bar.pack()
        self._fill_rect = self.bar.create_rectangle(
            0, 0, int(self._bar_width * 0.08), self._bar_height,
            fill="#6C9BD2", outline="",
        )

        self._progress = 0.08
        self.root.update_idletasks()
        self.root.deiconify()
        self.root.lift()
        self.root.update()

    def _tick_spinner(self):
        self._angle = (self._angle - 14) % 360
        self.spinner.itemconfigure(self._arc, start=self._angle)

    def set_progress(self, fraction: float, message: str = ""):
        self._progress = max(0.0, min(1.0, fraction))
        fill_w = max(4, int(self._bar_width * self._progress))
        self.bar.coords(self._fill_rect, 0, 0, fill_w, self._bar_height)
        self._tick_spinner()
        self.root.update()

    def advance_towards(self, max_fraction: float):
        if self._progress < max_fraction:
            self._progress = min(max_fraction, self._progress + 0.018)
            fill_w = max(4, int(self._bar_width * self._progress))
            self.bar.coords(self._fill_rect, 0, 0, fill_w, self._bar_height)
        self._tick_spinner()
        self.root.update()

    def close(self):
        try:
            self.root.destroy()
        except Exception:
            pass
