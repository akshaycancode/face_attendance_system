"""
ui/widgets/analytics_chart.py
==============================
Pure Tkinter Canvas-based charts (no matplotlib).
Supports line chart, bar chart, and donut chart.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from ui.theme import ThemeManager, Fonts, Spacing


class LineChart(tk.Canvas):
    """
    Canvas line chart with grid, labels, data points, and area fill.
    Matches the attendance trend chart in the EduVision reference.
    """

    def __init__(self, parent, title="Chart", labels=None,
                 values=None, **kwargs):
        self._theme = ThemeManager()
        self._title = title
        self._labels = labels or []
        self._values = values or []

        super().__init__(parent, highlightthickness=0,
                         bg=self._theme.get("surface"), **kwargs)
        self.bind("<Configure>", lambda e: self._draw())

    def set_data(self, labels: list, values: list):
        self._labels = labels
        self._values = values
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 80 or h < 80:
            return

        t = self._theme
        pad = Spacing.CARD_PAD
        title_h = 40

        # Background
        self.create_rectangle(0, 0, w, h, fill=t.get("surface"), outline="")

        # Title
        self.create_text(pad, title_h // 2, text=self._title,
                         font=Fonts.TITLE_SM, fill=t.get("text"), anchor="w")

        if not self._values:
            self.create_text(w // 2, h // 2, text="No data",
                             font=Fonts.BODY, fill=t.get("text_muted"))
            return

        # Chart area
        left = pad + 40
        right = w - pad
        top = title_h + 10
        bottom = h - pad - 25
        chart_w = right - left
        chart_h = bottom - top

        max_val = max(self._values) if self._values else 1
        if max_val == 0:
            max_val = 1

        # Y-axis grid lines and labels
        for i in range(5):
            y = top + (chart_h * i / 4)
            val = max_val * (1 - i / 4)
            self.create_line(left, y, right, y, fill=t.get("chart_grid"),
                             dash=(2, 4))
            label = f"{int(val)}" if val >= 10 else f"{val:.1f}"
            self.create_text(left - 6, y, text=label, anchor="e",
                             font=Fonts.BODY_XS, fill=t.get("text_muted"))

        # Data points and line
        n = len(self._values)
        if n < 2:
            return

        points = []
        for i, val in enumerate(self._values):
            x = left + (chart_w * i / (n - 1))
            y = bottom - (chart_h * val / max_val)
            points.append((x, y))

        # Area fill
        fill_points = [left, bottom]
        for x, y in points:
            fill_points.extend([x, y])
        fill_points.extend([right, bottom])
        self.create_polygon(fill_points, fill=t.get("chart_fill"),
                            outline="", smooth=True)

        # Line
        line_coords = []
        for x, y in points:
            line_coords.extend([x, y])
        self.create_line(line_coords, fill=t.get("chart_line"),
                         width=2, smooth=True)

        # Data points
        for i, (x, y) in enumerate(points):
            self.create_oval(x - 4, y - 4, x + 4, y + 4,
                             fill=t.get("surface"),
                             outline=t.get("chart_dot"), width=2)

        # X-axis labels
        for i, label in enumerate(self._labels):
            if i < n:
                x = left + (chart_w * i / (n - 1))
                self.create_text(x, bottom + 14, text=label,
                                 font=Fonts.BODY_XS, fill=t.get("text_muted"))


class BarChart(tk.Canvas):
    """Canvas bar chart with labels and values."""

    def __init__(self, parent, title="Chart", labels=None,
                 values=None, **kwargs):
        self._theme = ThemeManager()
        self._title = title
        self._labels = labels or []
        self._values = values or []

        super().__init__(parent, highlightthickness=0,
                         bg=self._theme.get("surface"), **kwargs)
        self.bind("<Configure>", lambda e: self._draw())

    def set_data(self, labels: list, values: list):
        self._labels = labels
        self._values = values
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 80 or h < 80:
            return

        t = self._theme
        pad = Spacing.CARD_PAD
        title_h = 40

        self.create_rectangle(0, 0, w, h, fill=t.get("surface"), outline="")
        self.create_text(pad, title_h // 2, text=self._title,
                         font=Fonts.TITLE_SM, fill=t.get("text"), anchor="w")

        if not self._values:
            return

        left = pad + 30
        right = w - pad
        top = title_h + 10
        bottom = h - pad - 25
        chart_w = right - left
        chart_h = bottom - top

        n = len(self._values)
        max_val = max(self._values) if self._values else 1
        if max_val == 0:
            max_val = 1

        bar_width = max(chart_w / (n * 2), 8)
        gap = chart_w / n

        for i, val in enumerate(self._values):
            x = left + gap * i + gap / 2 - bar_width / 2
            bar_h = chart_h * val / max_val
            y = bottom - bar_h

            # Rounded top bar
            self.create_rectangle(x, y + 4, x + bar_width, bottom,
                                  fill=t.get("primary"), outline="")
            self.create_oval(x, y, x + bar_width, y + 8,
                             fill=t.get("primary"), outline="")

            # Label
            if i < len(self._labels):
                self.create_text(x + bar_width / 2, bottom + 12,
                                 text=self._labels[i], font=Fonts.BODY_XS,
                                 fill=t.get("text_muted"))


class DonutChart(tk.Canvas):
    """Canvas donut chart for percentage display."""

    def __init__(self, parent, title="", value=0, max_value=100,
                 color="primary", **kwargs):
        self._theme = ThemeManager()
        self._title = title
        self._value = value
        self._max_value = max_value
        self._color_key = color

        super().__init__(parent, highlightthickness=0,
                         bg=self._theme.get("surface"), **kwargs)
        self.bind("<Configure>", lambda e: self._draw())

    def set_value(self, value, max_value=None):
        self._value = value
        if max_value is not None:
            self._max_value = max_value
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 40 or h < 40:
            return

        t = self._theme
        cx, cy = w // 2, h // 2
        r = min(w, h) // 2 - 10
        thickness = max(r // 4, 6)

        # Background ring
        self.create_oval(cx - r, cy - r, cx + r, cy + r,
                         outline=t.get("confidence_bg"), width=thickness)

        # Value arc
        pct = self._value / self._max_value if self._max_value else 0
        extent = 360 * min(pct, 1.0)
        self.create_arc(cx - r, cy - r, cx + r, cy + r,
                        start=90, extent=-extent,
                        outline=t.get(self._color_key), width=thickness,
                        style="arc")

        # Center text
        display = f"{pct * 100:.1f}%"
        self.create_text(cx, cy - 6, text=display,
                         font=(Fonts.FAMILY, 16, "bold"), fill=t.get("text"))
        if self._title:
            self.create_text(cx, cy + 14, text=self._title,
                             font=Fonts.BODY_XS, fill=t.get("text_muted"))
