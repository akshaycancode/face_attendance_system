"""
ui/pages/reports_page.py
==========================
Report generation page — export attendance and student data to CSV.

Provides cards for exporting attendance by date and exporting all students,
with a preview Treeview and status feedback.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.modern_button import ModernButton


class ReportsPage(ttk.Frame):
    """
    Report generation page.

    Layout
    ------
    - Title bar with 'Reports' heading
    - Card: Export Attendance — date entry + export button
    - Card: Export Students — export button
    - Status label showing last export path
    - Preview area (Treeview) showing data before export
    """

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)

        self._build_ui()

    # ── UI Construction ────────────────────────────────────────────────

    def _build_ui(self):
        """Build the full page layout."""
        t = self._theme

        # ── Title bar ──────────────────────────────────────────────────
        title_bar = tk.Frame(self, bg=t.get("bg"))
        title_bar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XXL, Spacing.MD))

        tk.Label(
            title_bar, text="Reports", font=Fonts.TITLE_XL,
            fg=t.get("text"), bg=t.get("bg"),
        ).pack(side="left")

        # ── Export cards container ─────────────────────────────────────
        cards_frame = tk.Frame(self, bg=t.get("bg"))
        cards_frame.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.LG))
        cards_frame.columnconfigure(0, weight=1)
        cards_frame.columnconfigure(1, weight=1)

        # ── Card 1: Export Attendance ──────────────────────────────────
        att_card = tk.Frame(cards_frame, bg=t.get("surface"),
                            highlightbackground=t.get("border"),
                            highlightthickness=1)
        att_card.grid(row=0, column=0, sticky="nsew",
                      padx=(0, Spacing.SM), pady=0)

        pad = Spacing.CARD_PAD

        tk.Label(
            att_card, text="📋 Export Attendance", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.SM), anchor="w")

        tk.Label(
            att_card, text="Export attendance records for a specific date to CSV.",
            font=Fonts.BODY_SM, fg=t.get("text_muted"), bg=t.get("surface"),
            wraplength=300, justify="left",
        ).pack(padx=pad, pady=(0, Spacing.MD), anchor="w")

        att_row = tk.Frame(att_card, bg=t.get("surface"))
        att_row.pack(fill="x", padx=pad, pady=(0, pad))

        tk.Label(
            att_row, text="Date:", font=Fonts.BODY,
            fg=t.get("text_secondary"), bg=t.get("surface"),
        ).pack(side="left", padx=(0, Spacing.SM))

        self._att_date_var = tk.StringVar(
            value=datetime.now().strftime("%Y-%m-%d"))
        att_entry = tk.Entry(
            att_row, textvariable=self._att_date_var, font=Fonts.INPUT,
            fg=t.get("text"), bg=t.get("input_bg"), relief="flat", bd=4,
            width=14, highlightbackground=t.get("border"), highlightthickness=1,
        )
        att_entry.pack(side="left", padx=Spacing.SM)

        preview_att_btn = ModernButton(
            att_row, text="Preview", color="secondary", height=32,
            command=self._preview_attendance,
        )
        preview_att_btn.pack(side="left", padx=(Spacing.SM, Spacing.SM))

        export_att_btn = ModernButton(
            att_row, text="Export CSV", color="primary", height=32,
            command=self._export_attendance,
        )
        export_att_btn.pack(side="left")

        # ── Card 2: Export Students ────────────────────────────────────
        stu_card = tk.Frame(cards_frame, bg=t.get("surface"),
                            highlightbackground=t.get("border"),
                            highlightthickness=1)
        stu_card.grid(row=0, column=1, sticky="nsew", pady=0)

        tk.Label(
            stu_card, text="👥 Export Students", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.SM), anchor="w")

        tk.Label(
            stu_card, text="Export all student records (active and inactive) to CSV.",
            font=Fonts.BODY_SM, fg=t.get("text_muted"), bg=t.get("surface"),
            wraplength=300, justify="left",
        ).pack(padx=pad, pady=(0, Spacing.MD), anchor="w")

        stu_btn_row = tk.Frame(stu_card, bg=t.get("surface"))
        stu_btn_row.pack(fill="x", padx=pad, pady=(0, pad))

        preview_stu_btn = ModernButton(
            stu_btn_row, text="Preview", color="secondary", height=32,
            command=self._preview_students,
        )
        preview_stu_btn.pack(side="left", padx=(0, Spacing.SM))

        export_stu_btn = ModernButton(
            stu_btn_row, text="Export CSV", color="success", height=32,
            command=self._export_students,
        )
        export_stu_btn.pack(side="left")

        # ── Status label ───────────────────────────────────────────────
        self._status_label = tk.Label(
            self, text="No exports yet.", font=Fonts.BODY_SM,
            fg=t.get("text_muted"), bg=t.get("bg"),
        )
        self._status_label.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.MD))

        # ── Preview area ───────────────────────────────────────────────
        preview_frame = tk.Frame(self, bg=t.get("surface"),
                                 highlightbackground=t.get("border"),
                                 highlightthickness=1)
        preview_frame.pack(fill="both", expand=True,
                           padx=Spacing.XXL, pady=(0, Spacing.XXL))

        preview_title = tk.Label(
            preview_frame, text="Preview", font=Fonts.TITLE_SM,
            fg=t.get("text"), bg=t.get("surface"),
        )
        preview_title.pack(padx=pad, pady=(Spacing.SM, Spacing.XS), anchor="w")

        self._preview_tree = ttk.Treeview(
            preview_frame, show="headings", selectmode="none",
        )
        preview_scroll = ttk.Scrollbar(
            preview_frame, orient="vertical",
            command=self._preview_tree.yview,
        )
        self._preview_tree.configure(yscrollcommand=preview_scroll.set)

        self._preview_tree.pack(side="left", fill="both", expand=True,
                                padx=Spacing.SM, pady=(0, Spacing.SM))
        preview_scroll.pack(side="right", fill="y", pady=(0, Spacing.SM))

    # ── Preview Actions ────────────────────────────────────────────────

    def _preview_attendance(self):
        """Load and display attendance records in the preview Treeview."""
        date_str = self._att_date_var.get().strip()
        if not date_str:
            messagebox.showwarning("Input Error", "Please enter a date.")
            return

        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Format Error",
                                   "Date must be in YYYY-MM-DD format.")
            return

        try:
            from services.attendance_service import get_attendance_by_date
            records = get_attendance_by_date(date_str)
        except Exception as exc:
            messagebox.showerror("Error", f"Could not load data:\n{exc}")
            return

        # Configure columns
        cols = ("roll_no", "name", "in_time", "out_time", "status")
        headers = ("Roll No", "Name", "IN Time", "OUT Time", "Status")
        widths = (100, 180, 140, 140, 90)

        self._preview_tree.delete(*self._preview_tree.get_children())
        self._preview_tree["columns"] = cols

        for col, header, width in zip(cols, headers, widths):
            self._preview_tree.heading(col, text=header)
            self._preview_tree.column(col, width=width, minwidth=width)

        t = self._theme
        self._preview_tree.tag_configure("even", background=t.get("surface"))
        self._preview_tree.tag_configure("odd", background=t.get("bg"))

        for i, rec in enumerate(records):
            tag = "even" if i % 2 == 0 else "odd"
            self._preview_tree.insert("", "end", values=(
                rec.get("roll_no", ""),
                rec.get("name", ""),
                rec.get("in_time", "--"),
                rec.get("out_time", "--"),
                rec.get("status", ""),
            ), tags=(tag,))

        self._status_label.configure(
            text=f"Preview: {len(records)} attendance record(s) for {date_str}",
            fg=self._theme.get("text_secondary"),
        )

    def _preview_students(self):
        """Load and display student records in the preview Treeview."""
        try:
            from database.student_repository import get_all_students
            students = get_all_students(active_only=False)
        except Exception as exc:
            messagebox.showerror("Error", f"Could not load students:\n{exc}")
            return

        cols = ("id", "roll_no", "name", "class_name", "section", "status")
        headers = ("ID", "Roll No", "Name", "Class", "Section", "Status")
        widths = (50, 100, 180, 80, 70, 80)

        self._preview_tree.delete(*self._preview_tree.get_children())
        self._preview_tree["columns"] = cols

        for col, header, width in zip(cols, headers, widths):
            self._preview_tree.heading(col, text=header)
            self._preview_tree.column(col, width=width, minwidth=width)

        t = self._theme
        self._preview_tree.tag_configure("even", background=t.get("surface"))
        self._preview_tree.tag_configure("odd", background=t.get("bg"))

        for i, s in enumerate(students):
            tag = "even" if i % 2 == 0 else "odd"
            self._preview_tree.insert("", "end", values=(
                s.get("id", ""),
                s.get("roll_no", ""),
                s.get("name", ""),
                s.get("class_name", ""),
                s.get("section", ""),
                s.get("status", ""),
            ), tags=(tag,))

        self._status_label.configure(
            text=f"Preview: {len(students)} student(s)",
            fg=self._theme.get("text_secondary"),
        )

    # ── Export Actions ─────────────────────────────────────────────────

    def _export_attendance(self):
        """Export attendance CSV for the entered date."""
        date_str = self._att_date_var.get().strip()
        if not date_str:
            messagebox.showwarning("Input Error", "Please enter a date.")
            return

        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Format Error",
                                   "Date must be in YYYY-MM-DD format.")
            return

        try:
            from services.export_service import export_attendance_by_date
            path = export_attendance_by_date(date_str)

            if path:
                self._status_label.configure(
                    text=f"✅ Exported: {path}",
                    fg=self._theme.get("success_text"),
                )
                messagebox.showinfo("Export Complete",
                                    f"Attendance exported to:\n{path}")
            else:
                self._status_label.configure(
                    text="No records to export for this date.",
                    fg=self._theme.get("warning_text"),
                )
                messagebox.showinfo("No Data",
                                    "No attendance records for this date.")
        except Exception as exc:
            self._status_label.configure(
                text=f"Export failed: {exc}",
                fg=self._theme.get("danger_text"),
            )
            messagebox.showerror("Export Error", f"Export failed:\n{exc}")

    def _export_students(self):
        """Export all students to CSV."""
        try:
            from services.export_service import export_students
            path = export_students()

            if path:
                self._status_label.configure(
                    text=f"✅ Exported: {path}",
                    fg=self._theme.get("success_text"),
                )
                messagebox.showinfo("Export Complete",
                                    f"Students exported to:\n{path}")
            else:
                self._status_label.configure(
                    text="No students to export.",
                    fg=self._theme.get("warning_text"),
                )
                messagebox.showinfo("No Data", "No student records found.")
        except Exception as exc:
            self._status_label.configure(
                text=f"Export failed: {exc}",
                fg=self._theme.get("danger_text"),
            )
            messagebox.showerror("Export Error", f"Export failed:\n{exc}")

    # ── Public API ─────────────────────────────────────────────────────

    def refresh(self):
        """Reset status and clear preview."""
        self._status_label.configure(
            text="Ready to generate reports.",
            fg=self._theme.get("text_muted"),
        )
