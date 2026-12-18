"""Right-hand info panel for the rebuilt dark UI.

InfoPanel is a tkinter Frame with five sections top to bottom:
algorithm title, static algorithm info (from ui.algorithm_info), live run
stats, a colour legend of the cell states, and the keyboard controls.

The app drives it exclusively through the public methods
``set_algorithm(key)``, ``set_stats(stats)``, ``set_heuristic(name)`` and
``set_status(status)``. This module imports tkinter at the top level (safe:
importing tkinter never opens a window) but never creates a ``tk.Tk()`` and
never instantiates widgets at import time.
"""

import tkinter as tk
from ui.algorithm_info import ALGORITHMS

# palette
BG = "#161b2b"       # panel background
HEADING = "#f5c542"  # section headings / algorithm title
BODY = "#e6e9f2"     # normal text
MUTED = "#9aa4bf"    # secondary text (controls, stat labels)
POSITIVE = "#3ddc84" # e.g. "Path found"
NEGATIVE = "#f05a6e" # e.g. "No path"
GRID_LINE = "#1e2740"  # separators and swatch outlines

WIDTH = 340
PANEL_MAX = 510  # 1.5 x WIDTH — the app stops widening the panel here
WRAP = 304  # wraplength for the description label (WIDTH - 36 margin)

# Legend: 8 cell states, (label, colour).
LEGEND = (
    ("Empty", "#26304a"),
    ("Start", "#3ddc6a"),
    ("Goal", "#f05a6e"),
    ("Wall", "#0b0f1a"),
    ("Frontier", "#2ec4a6"),
    ("Visited", "#5b6fc0"),
    ("Shortest path", "#ffd23f"),
    ("Weighted terrain", "#9a7040"),
)

# Controls: (key hint, description), rendered muted.
CONTROLS = (
    ("1-5", "select algorithm"),
    ("Space", "run / pause"),
    ("R", "reset"),
    ("C", "clear results"),
    ("M", "maze"),
    ("G", "weights"),
    ("H", "heuristic"),
    ("Up/Down", "playback speed"),
    ("W (hold)", "paints walls"),
)

# Live stats: (stats key, row label, value formatter). set_stats() receives a
# dict with exactly the keys listed here.
STATS = (
    ("expanded", "Expanded", lambda v: str(int(v))),
    ("frontier_max", "Frontier max", lambda v: str(int(v))),
    ("path_length", "Path length", lambda v: str(int(v))),
    ("time_s", "Time", lambda v: f"{float(v):.4f} s"),
    ("open_cells", "Open cells", lambda v: str(int(v))),
    ("speed", "Speed", lambda v: f"{int(v)} steps/s"),
)


class InfoPanel(tk.Frame):
    """Dark info panel shown to the right of the grid canvas."""

    def __init__(self, parent=None, algorithm_key: int = 1):
        super().__init__(parent, bg=BG, width=WIDTH, padx=14, pady=12)
        # pack_propagate(False) makes the `width` option the packed width, so
        # set_width() can resize the panel at runtime
        self.pack_propagate(False)

        self._heuristic_name = "Manhattan"
        self._stat_values: dict[str, tk.Label] = {}

        # (1) title + status
        self._title_label = tk.Label(
            self, text="", bg=BG, fg=HEADING,
            font=("Segoe UI", 13, "bold"), anchor="w", justify="left",
            wraplength=WRAP,
        )
        self._title_label.pack(fill="x")

        self._status_label = tk.Label(
            self, text="Ready", bg=BG, fg=MUTED,
            font=("Segoe UI", 10), anchor="w",
        )
        self._status_label.pack(fill="x", pady=(2, 0))

        self._add_separator()

        # (2) algorithm info
        self._add_heading("Algorithm info")
        self._complexity_label = self._add_info_row("Complexity")[1]
        self._frontier_label = self._add_info_row("Frontier")[1]
        self._heuristic_row, self._heuristic_label = self._add_info_row(
            "Heuristic"
        )
        self._description_label = tk.Label(
            self, text="", bg=BG, fg=BODY,
            font=("Segoe UI", 9), anchor="w", justify="left",
            wraplength=WRAP,
        )
        self._description_label.pack(fill="x", pady=(6, 0))

        self._add_separator()

        # (3) live stats
        self._add_heading("Live stats")
        for key, label, _fmt in STATS:
            row = tk.Frame(self, bg=BG)
            row.pack(fill="x", pady=1)
            tk.Label(
                row, text=label, bg=BG, fg=MUTED,
                font=("Segoe UI", 9), anchor="w",
            ).pack(side="left")
            value = tk.Label(
                row, text="-", bg=BG, fg=BODY,
                font=("Segoe UI", 9, "bold"), anchor="e",
            )
            value.pack(side="right")
            self._stat_values[key] = value

        self._add_separator()

        # (4) legend
        self._add_heading("Legend")
        for name, colour in LEGEND:
            swatch_row = tk.Frame(self, bg=BG)
            swatch_row.pack(fill="x", pady=1)
            swatch = tk.Canvas(
                swatch_row, width=14, height=14, bg=BG, highlightthickness=0,
            )
            swatch.pack(side="left")
            swatch.create_rectangle(
                1, 1, 13, 13, fill=colour, outline=GRID_LINE
            )
            tk.Label(
                swatch_row, text=name, bg=BG, fg=BODY,
                font=("Segoe UI", 9), anchor="w",
            ).pack(side="left", padx=(8, 0))

        self._add_separator()

        # (5) controls
        self._add_heading("Controls")
        for key_hint, description in CONTROLS:
            row = tk.Frame(self, bg=BG)
            row.pack(fill="x", pady=1)
            tk.Label(
                row, text=key_hint, bg=BG, fg=BODY,
                font=("Segoe UI", 9, "bold"), anchor="w", width=10,
            ).pack(side="left")
            tk.Label(
                row, text=description, bg=BG, fg=MUTED,
                font=("Segoe UI", 9), anchor="w",
            ).pack(side="left")

        self.set_algorithm(algorithm_key)
        self.set_stats({key: 0 for key, _label, _fmt in STATS})

    # small layout helpers

    def _add_heading(self, text: str) -> None:
        tk.Label(
            self, text=text, bg=BG, fg=HEADING,
            font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(fill="x", pady=(8, 2))

    def _add_info_row(self, label: str) -> tuple[tk.Frame, tk.Label]:
        """Pack a 'Label: value' row; returns (row frame, value label)."""
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=1)
        tk.Label(
            row, text=label, bg=BG, fg=MUTED,
            font=("Segoe UI", 9), anchor="w", width=10,
        ).pack(side="left")
        value_label = tk.Label(
            row, text="", bg=BG, fg=BODY,
            font=("Segoe UI", 9), anchor="w", justify="left",
            wraplength=WRAP - 60,
        )
        value_label.pack(side="left", fill="x", expand=True)
        return row, value_label

    def _add_separator(self) -> None:
        tk.Frame(self, bg=GRID_LINE, height=1).pack(fill="x", pady=(8, 0))

    # public API (called by the app)

    def set_algorithm(self, key: int) -> None:
        """Show the title/info for algorithm ``key`` (1-5)."""
        info = ALGORITHMS.get(key)
        if info is None:  # unbound slot (keys 6-9 reserved for future work)
            self._title_label.config(text=f"Algorithm {key} (not implemented)")
            self._complexity_label.config(text="-")
            self._frontier_label.config(text="-")
            self._heuristic_row.pack_forget()
            self._description_label.config(text="")
            return

        self._title_label.config(text=info["name"])
        self._complexity_label.config(text=info["complexity"])
        self._frontier_label.config(text=info["frontier"])
        self._description_label.config(text=info["description"])
        if info["heuristics"] is None:
            self._heuristic_row.pack_forget()
        else:
            self._heuristic_label.config(text=self._heuristic_name)
            self._heuristic_row.pack(
                fill="x", pady=1, after=self._frontier_label.master
            )

    def set_stats(self, stats: dict) -> None:
        """Update the live-stat rows.

        ``stats`` has exactly the keys 'expanded', 'frontier_max',
        'path_length', 'time_s', 'open_cells', 'speed'.
        """
        for key, _label, fmt in STATS:
            self._stat_values[key].config(text=fmt(stats.get(key, 0)))

    def set_heuristic(self, name: str) -> None:
        """Show the currently selected heuristic name (A*/Greedy only)."""
        self._heuristic_name = name
        self._heuristic_label.config(text=name)

    def set_width(self, width: int) -> None:
        """Resize the panel horizontally, re-wrapping text to fit."""
        self.config(width=width)
        wrap = max(1, width - 36)  # same margin as WIDTH=340 -> WRAP=304
        self._title_label.config(wraplength=wrap)
        self._description_label.config(wraplength=wrap)
        for label in (
            self._complexity_label,
            self._frontier_label,
            self._heuristic_label,
        ):
            label.config(wraplength=max(1, wrap - 60))

    def set_status(self, status: str) -> None:
        """Show a run status line, e.g. Running / Paused / Path found."""
        self._status_label.config(text=status)
        lowered = status.lower()
        if "no path" in lowered:
            colour = NEGATIVE
        elif "found" in lowered:
            colour = POSITIVE
        else:
            colour = BODY
        self._status_label.config(fg=colour)