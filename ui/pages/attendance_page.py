"""
ui/pages/attendance_page.py
=============================
Attendance history page — view, filter by date, and export attendance records.

Displays a Treeview table of attendance records joined with student info,
with summary stats and CSV export capability.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.modern_button import ModernButton


class AttendancePage(ttk.Frame):
    """
    Attendance history page.

    Layout
    ------
    - Title bar with 'Attendance History' heading
    - Date picker row with Load button
    - Summary stat bar: Present / Exit / Total counts
    - Treeview table: Roll, Name, Class, IN Time, OUT Time, Status
    - Export CSV button at bottom
    """

    COLUMNS = ("roll_no", "name", "class_name", "in_time", "out_time", "status")
    HEADERS = ("Roll No", "Name", "Class", "IN Time", "OUT Time", "Status")
    WIDTHS  = (100, 180, 100, 140, 140, 90)

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)

        self._records = []
        self._build_ui()
        # Load today's data after widget is drawn
        self.after(100, lambda: self._load(self._date_var.get()))

    # ── UI Construction ────────────────────────────────────────────────

    def _build_ui(self):
        """Build the full page layout."""
        t = self._theme

        # ── Title bar ──────────────────────────────────────────────────
        title_bar = tk.Frame(self, bg=t.get("bg"))
        title_bar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XXL, Spacing.MD))

        tk.Label(
            title_bar, text="Attendance History", font=Fonts.TITLE_XL,
            fg=t.get("text"), bg=t.get("bg"),
        ).pack(side="left")

        # ── Date picker row ────────────────────────────────────────────
        date_row = tk.Frame(self, bg=t.get("surface"),
                            highlightbackground=t.get("border"),
                            highlightthickness=1)
        date_row.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.MD))

        inner_pad = Spacing.CARD_PAD

        tk.Label(
            date_row, text="Date:", font=Fonts.BODY,
            fg=t.get("text_secondary"), bg=t.get("surface"),
        ).pack(side="left", padx=(inner_pad, Spacing.SM), pady=Spacing.SM)

        self._date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        date_entry = tk.Entry(
            date_row, textvariable=self._date_var, font=Fonts.INPUT,
            fg=t.get("text"), bg=t.get("input_bg"), relief="flat", bd=4,
            width=14, highlightbackground=t.get("border"), highlightthickness=1,
        )
        date_entry.pack(side="left", padx=Spacing.SM, pady=Spacing.SM)
        date_entry.bind("<Return>", lambda e: self._load(self._date_var.get()))

        load_btn = ModernButton(
            date_row, text="Load", color="primary", height=32,
            command=lambda: self._load(self._date_var.get()),
        )
        load_btn.pack(side="left", padx=Spacing.SM, pady=Spacing.SM)

        # ── Summary stat bar ───────────────────────────────────────────
        stat_bar = tk.Frame(self, bg=t.get("bg"))
        stat_bar.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.MD))

        self._stat_labels = {}
        for key, label_text, color_key in [
            ("present", "Present", "success"),
            ("exit", "Exits", "info"),
            ("total", "Total Records", "primary"),
        ]:
            card = tk.Frame(stat_bar, bg=t.get("surface"),
                            highlightbackground=t.get("border"),
                            highlightthickness=1)
            card.pack(side="left", fill="x", expand=True,
                      padx=(0, Spacing.SM), pady=0)

            tk.Label(
                card, text=label_text, font=Fonts.BODY_SM,
                fg=t.get("text_muted"), bg=t.get("surface"),
            ).pack(padx=Spacing.MD, pady=(Spacing.SM, 0), anchor="w")

            value_lbl = tk.Label(
                card, text="0", font=Fonts.TITLE_LG,
                fg=t.get(color_key), bg=t.get("surface"),
            )
            value_lbl.pack(padx=Spacing.MD, pady=(0, Spacing.SM), anchor="w")
            self._stat_labels[key] = value_lbl

        # ── Treeview table ─────────────────────────────────────────────
        table_frame = tk.Frame(self, bg=t.get("surface"),
                               highlightbackground=t.get("border"),
                               highlightthickness=1)
        table_frame.pack(fill="both", expand=True,
                         padx=Spacing.XXL, pady=(0, Spacing.MD))

        self._tree = ttk.Treeview(
            table_frame, columns=self.COLUMNS,
            show="headings", selectmode="browse",
        )

        for col, header, width in zip(self.COLUMNS, self.HEADERS, self.WIDTHS):
            self._tree.heading(col, text=header)
            self._tree.column(col, width=width, minwidth=width)

        scroll = ttk.Scrollbar(table_frame, orient="vertical",
                                command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)

        self._tree.pack(side="left", fill="both", expand=True, padx=Spacing.SM,
                        pady=Spacing.SM)
        scroll.pack(side="right", fill="y", pady=Spacing.SM)

        # Alternating row tags
        self._tree.tag_configure("even", background=t.get("surface"))
        self._tree.tag_configure("odd", background=t.get("bg"))
        self._tree.tag_configure("present", foreground=t.get("success_text"))
        self._tree.tag_configure("absent", foreground=t.get("danger_text"))

        # ── Bottom bar ─────────────────────────────────────────────────
        bottom = tk.Frame(self, bg=t.get("bg"))
        bottom.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.XXL))

        self._status_label = tk.Label(
            bottom, text="", font=Fonts.BODY_SM,
            fg=t.get("text_muted"), bg=t.get("bg"),
        )
        self._status_label.pack(side="left")

        export_btn = ModernButton(
            bottom, text="Export CSV", color="success", height=34,
            command=self._export,
        )
        export_btn.pack(side="right")

    # ── Data Loading ───────────────────────────────────────────────────

    def _load(self, date_str: str):
        """
        Load attendance records for the given date string.

        Parameters
        ----------
        date_str : str
            Date in YYYY-MM-DD format.
        """
        date_str = date_str.strip()
        if not date_str:
            messagebox.showwarning("Input Error", "Please enter a date.")
            return

        # Validate date format
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Format Error",
                                   "Date must be in YYYY-MM-DD format.")
            return

        try:
            from services.attendance_service import get_attendance_by_date
            self._records = get_attendance_by_date(date_str)
        except Exception as exc:
            messagebox.showerror("Error", f"Could not load attendance:\n{exc}")
            self._records = []

        # Populate table
        self._tree.delete(*self._tree.get_children())
        for i, rec in enumerate(self._records):
            tag = "even" if i % 2 == 0 else "odd"
            self._tree.insert("", "end", values=(
                rec.get("roll_no", ""),
                rec.get("name", ""),
                rec.get("class_name", ""),
                rec.get("in_time", "--"),
                rec.get("out_time", "--"),
                rec.get("status", ""),
            ), tags=(tag,))

        # Update summary stats
        present = sum(1 for r in self._records if r.get("in_time"))
        exits = sum(1 for r in self._records if r.get("out_time"))
        total = len(self._records)

        self._stat_labels["present"].configure(text=str(present))
        self._stat_labels["exit"].configure(text=str(exits))
        self._stat_labels["total"].configure(text=str(total))

        self._status_label.configure(
            text=f"Showing {total} record(s) for {date_str}")

    # ── Export ─────────────────────────────────────────────────────────

    def _export(self):
        """Export current date's attendance to CSV via export service."""
        date_str = self._date_var.get().strip()
        if not date_str:
            messagebox.showwarning("Input Error", "Please enter a date first.")
            return

        try:
            from services.export_service import export_attendance_by_date
            path = export_attendance_by_date(date_str)

            if path:
                self._status_label.configure(
                    text=f"Exported to: {path}",
                    fg=self._theme.get("success_text"),
                )
                messagebox.showinfo("Export Complete",
                                    f"Attendance exported to:\n{path}")
            else:
                self._status_label.configure(
                    text="No records to export.",
                    fg=self._theme.get("warning_text"),
                )
                messagebox.showinfo("No Data",
                                    "No attendance records for this date.")
        except Exception as exc:
            messagebox.showerror("Export Error", f"Export failed:\n{exc}")

    # ── Public API ─────────────────────────────────────────────────────

    def refresh(self):
        """Reload data for the currently selected date."""
        self._load(self._date_var.get())
