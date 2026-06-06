"""
ui/widgets/student_table.py
============================
Styled Treeview for student listing with search and actions.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from tkinter import ttk
from ui.theme import ThemeManager, Fonts, Spacing


class StudentTable(ttk.Frame):
    """
    Student table with search filter, alternating rows, and action buttons.
    """

    COLUMNS = ("id", "roll_no", "name", "class_name", "section",
               "status", "embeddings")
    HEADERS = ("ID", "Roll No", "Name", "Class", "Section",
               "Status", "Samples")
    WIDTHS = (50, 100, 180, 80, 70, 80, 70)

    def __init__(self, parent, on_select=None, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="Card.TFrame", **kwargs)

        self._on_select = on_select
        self._all_data = []

        self._build()

    def _build(self):
        t = self._theme

        # ── Search bar ────────────────────────────────────────────────────
        search_frame = tk.Frame(self, bg=t.get("surface"))
        search_frame.pack(fill="x", padx=Spacing.CARD_PAD,
                          pady=(Spacing.CARD_PAD, Spacing.SM))

        search_border = tk.Frame(search_frame, bg=t.get("input_bg"),
                                 highlightbackground=t.get("border"),
                                 highlightthickness=1)
        search_border.pack(side="left", fill="x", expand=True)

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search)
        search_entry = tk.Entry(search_border, textvariable=self._search_var,
                                font=Fonts.INPUT, fg=t.get("text"),
                                bg=t.get("input_bg"), relief="flat", bd=4)
        search_entry.pack(fill="x", padx=4)
        search_entry.insert(0, "")

        # ── Treeview ──────────────────────────────────────────────────────
        tree_frame = tk.Frame(self, bg=t.get("surface"))
        tree_frame.pack(fill="both", expand=True,
                        padx=Spacing.SM, pady=(0, Spacing.SM))

        self._tree = ttk.Treeview(tree_frame, columns=self.COLUMNS,
                                   show="headings", selectmode="browse")

        for col, header, width in zip(self.COLUMNS, self.HEADERS, self.WIDTHS):
            self._tree.heading(col, text=header,
                               command=lambda c=col: self._sort_by(c))
            self._tree.column(col, width=width, minwidth=width)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical",
                                   command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Tags for alternating rows and status
        self._tree.tag_configure("even", background=t.get("surface"))
        self._tree.tag_configure("odd", background=t.get("bg"))
        self._tree.tag_configure("inactive",
                                  foreground=t.get("text_muted"))

    def load_data(self, students: list[dict]):
        """Load student data into the table."""
        self._all_data = students
        self._populate(students)

    def _populate(self, students: list[dict]):
        self._tree.delete(*self._tree.get_children())
        for i, s in enumerate(students):
            tags = ("even",) if i % 2 == 0 else ("odd",)
            if s.get("status") == "inactive":
                tags = ("inactive",)

            self._tree.insert("", "end",
                              values=(s.get("id", ""),
                                      s.get("roll_no", ""),
                                      s.get("name", ""),
                                      s.get("class_name", ""),
                                      s.get("section", ""),
                                      s.get("status", ""),
                                      s.get("embeddings", 0)),
                              tags=tags)

    def _on_search(self, *args):
        query = self._search_var.get().lower()
        if not query:
            self._populate(self._all_data)
            return
        filtered = [s for s in self._all_data
                    if query in s.get("name", "").lower()
                    or query in s.get("roll_no", "").lower()
                    or query in str(s.get("class_name", "")).lower()]
        self._populate(filtered)

    def _on_tree_select(self, event):
        sel = self._tree.selection()
        if sel and self._on_select:
            values = self._tree.item(sel[0], "values")
            if values:
                self._on_select({
                    "id": int(values[0]) if values[0] else 0,
                    "roll_no": values[1],
                    "name": values[2],
                    "class_name": values[3],
                    "section": values[4],
                    "status": values[5],
                    "embeddings": int(values[6]) if values[6] else 0,
                })

    def _sort_by(self, col):
        """Sort table by column."""
        items = [(self._tree.set(k, col), k)
                 for k in self._tree.get_children("")]
        try:
            items.sort(key=lambda x: int(x[0]) if x[0].isdigit() else x[0].lower())
        except (ValueError, AttributeError):
            items.sort(key=lambda x: x[0].lower())

        for idx, (_, k) in enumerate(items):
            self._tree.move(k, "", idx)
            tag = "even" if idx % 2 == 0 else "odd"
            self._tree.item(k, tags=(tag,))

    def get_selected(self) -> dict | None:
        sel = self._tree.selection()
        if not sel:
            return None
        values = self._tree.item(sel[0], "values")
        return {
            "id": int(values[0]) if values[0] else 0,
            "roll_no": values[1],
            "name": values[2],
        } if values else None

    def refresh(self):
        """Reload from current data."""
        self._populate(self._all_data)
