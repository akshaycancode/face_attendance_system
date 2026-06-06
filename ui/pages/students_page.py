"""
ui/pages/students_page.py
===========================
Student management page — list, add, edit, and deactivate students.

Uses StudentTable widget for the main listing, a detail panel on the right
for selected student info, and Toplevel dialogs for adding/editing students.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import tkinter as tk
from tkinter import ttk, messagebox
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.student_table import StudentTable
from ui.widgets.modern_button import ModernButton


class StudentsPage(ttk.Frame):
    """
    Student management page.

    Layout
    ------
    - Title bar with 'Students' heading and 'Add Student' button
    - Main area split: left = StudentTable, right = detail panel (hidden until selection)
    """

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)
        self.configure(style="TFrame")

        self._selected_student = None
        self._build_ui()
        self.after(100, self.refresh)

    # ── UI Construction ────────────────────────────────────────────────

    def _build_ui(self):
        """Build the full page layout."""
        t = self._theme

        # ── Title bar ──────────────────────────────────────────────────
        title_bar = tk.Frame(self, bg=t.get("bg"))
        title_bar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XXL, Spacing.MD))

        tk.Label(
            title_bar, text="Students", font=Fonts.TITLE_XL,
            fg=t.get("text"), bg=t.get("bg"),
        ).pack(side="left")

        self._add_btn = ModernButton(
            title_bar, text="+ Add Student", command=self._show_add_dialog,
            color="primary", height=36, icon="",
        )
        self._add_btn.pack(side="right")

        # ── Content area ───────────────────────────────────────────────
        content = tk.Frame(self, bg=t.get("bg"))
        content.pack(fill="both", expand=True, padx=Spacing.XXL, pady=(0, Spacing.XXL))

        # Left — student table
        self._table = StudentTable(content, on_select=self._on_student_select)
        self._table.pack(side="left", fill="both", expand=True)

        # Right — detail panel (initially hidden)
        self._detail_frame = tk.Frame(content, bg=t.get("surface"), width=280)
        self._detail_visible = False

    def _show_detail_panel(self, student: dict):
        """Display the selected student's info in the right panel."""
        t = self._theme

        # Clear previous content
        for w in self._detail_frame.winfo_children():
            w.destroy()

        if not self._detail_visible:
            self._detail_frame.pack(side="right", fill="y",
                                    padx=(Spacing.LG, 0), pady=0)
            self._detail_frame.pack_propagate(False)
            self._detail_visible = True

        # Border
        self._detail_frame.configure(
            highlightbackground=t.get("border"),
            highlightthickness=1,
        )

        pad = Spacing.CARD_PAD

        # Header
        tk.Label(
            self._detail_frame, text="Student Details",
            font=Fonts.TITLE_MD, fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.SM), anchor="w")

        # Separator
        ttk.Separator(self._detail_frame, orient="horizontal").pack(
            fill="x", padx=pad, pady=(0, Spacing.MD))

        # Info fields
        fields = [
            ("ID", str(student.get("id", ""))),
            ("Roll No", student.get("roll_no", "")),
            ("Name", student.get("name", "")),
            ("Class", student.get("class_name", "")),
            ("Section", student.get("section", "")),
            ("Status", student.get("status", "")),
            ("Samples", str(student.get("embeddings", 0))),
        ]

        for label, value in fields:
            row = tk.Frame(self._detail_frame, bg=t.get("surface"))
            row.pack(fill="x", padx=pad, pady=Spacing.XS)

            tk.Label(
                row, text=label, font=Fonts.BODY_SM,
                fg=t.get("text_muted"), bg=t.get("surface"), width=10,
                anchor="w",
            ).pack(side="left")

            # Status gets a colour badge
            if label == "Status":
                status_color = (t.get("success_text") if value == "active"
                                else t.get("danger_text"))
                tk.Label(
                    row, text=value, font=Fonts.BODY_SM,
                    fg=status_color, bg=t.get("surface"), anchor="w",
                ).pack(side="left", fill="x", expand=True)
            else:
                tk.Label(
                    row, text=value, font=Fonts.BODY_SM,
                    fg=t.get("text"), bg=t.get("surface"), anchor="w",
                ).pack(side="left", fill="x", expand=True)

        # Action buttons
        btn_frame = tk.Frame(self._detail_frame, bg=t.get("surface"))
        btn_frame.pack(fill="x", padx=pad, pady=(Spacing.XL, pad))

        edit_btn = ModernButton(
            btn_frame, text="Edit", command=lambda: self._show_edit_dialog(student),
            color="secondary", height=32,
        )
        edit_btn.pack(fill="x", pady=(0, Spacing.SM))

        if student.get("status") == "active":
            deactivate_btn = ModernButton(
                btn_frame, text="Deactivate",
                command=lambda: self._deactivate(student),
                color="danger", height=32,
            )
            deactivate_btn.pack(fill="x")

    def _hide_detail_panel(self):
        """Hide the detail panel."""
        if self._detail_visible:
            self._detail_frame.pack_forget()
            self._detail_visible = False

    # ── Events ─────────────────────────────────────────────────────────

    def _on_student_select(self, student: dict):
        """Handle student selection from the table."""
        self._selected_student = student
        self._show_detail_panel(student)

    # ── Add Student Dialog ─────────────────────────────────────────────

    def _show_add_dialog(self):
        """Open Toplevel dialog for adding a new student."""
        t = self._theme
        dlg = tk.Toplevel(self)
        dlg.title("Add Student")
        dlg.geometry("400x360")
        dlg.resizable(False, False)
        dlg.configure(bg=t.get("surface"))
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()

        pad = Spacing.CARD_PAD

        tk.Label(
            dlg, text="Add New Student", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.LG))

        # Entry fields
        entries = {}
        for field, label in [("roll_no", "Roll No *"),
                             ("name", "Name *"),
                             ("class_name", "Class"),
                             ("section", "Section")]:
            frame = tk.Frame(dlg, bg=t.get("surface"))
            frame.pack(fill="x", padx=pad, pady=Spacing.XS)

            tk.Label(
                frame, text=label, font=Fonts.BODY_SM,
                fg=t.get("text_secondary"), bg=t.get("surface"),
            ).pack(anchor="w")

            entry = tk.Entry(
                frame, font=Fonts.INPUT, fg=t.get("text"),
                bg=t.get("input_bg"), relief="flat", bd=4,
                highlightbackground=t.get("border"), highlightthickness=1,
            )
            entry.pack(fill="x", pady=(Spacing.XS, 0))
            entries[field] = entry

        # Buttons
        btn_frame = tk.Frame(dlg, bg=t.get("surface"))
        btn_frame.pack(fill="x", padx=pad, pady=(Spacing.XL, pad))

        cancel_btn = ModernButton(
            btn_frame, text="Cancel", command=dlg.destroy,
            color="secondary", height=34,
        )
        cancel_btn.pack(side="right", padx=(Spacing.SM, 0))

        save_btn = ModernButton(
            btn_frame, text="Save",
            command=lambda: self._add_student(entries, dlg),
            color="primary", height=34,
        )
        save_btn.pack(side="right")

    def _add_student(self, entries: dict, dialog: tk.Toplevel):
        """Validate and add student to database."""
        roll_no = entries["roll_no"].get().strip()
        name = entries["name"].get().strip()
        class_name = entries["class_name"].get().strip() or None
        section = entries["section"].get().strip() or None

        if not roll_no or not name:
            messagebox.showwarning("Validation Error",
                                   "Roll No and Name are required.",
                                   parent=dialog)
            return

        try:
            from database.student_repository import add_student
            add_student(roll_no, name, class_name, section)
            dialog.destroy()
            messagebox.showinfo("Success", f"Student '{name}' added successfully.")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error",
                                 f"Could not add student:\n{exc}",
                                 parent=dialog)

    # ── Edit Student Dialog ────────────────────────────────────────────

    def _show_edit_dialog(self, student: dict):
        """Open Toplevel dialog for editing a student."""
        t = self._theme
        dlg = tk.Toplevel(self)
        dlg.title("Edit Student")
        dlg.geometry("400x340")
        dlg.resizable(False, False)
        dlg.configure(bg=t.get("surface"))
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()

        pad = Spacing.CARD_PAD

        tk.Label(
            dlg, text="Edit Student", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.LG))

        entries = {}
        defaults = {
            "name": student.get("name", ""),
            "class_name": student.get("class_name", ""),
            "section": student.get("section", ""),
        }

        for field, label in [("name", "Name"),
                             ("class_name", "Class"),
                             ("section", "Section")]:
            frame = tk.Frame(dlg, bg=t.get("surface"))
            frame.pack(fill="x", padx=pad, pady=Spacing.XS)

            tk.Label(
                frame, text=label, font=Fonts.BODY_SM,
                fg=t.get("text_secondary"), bg=t.get("surface"),
            ).pack(anchor="w")

            entry = tk.Entry(
                frame, font=Fonts.INPUT, fg=t.get("text"),
                bg=t.get("input_bg"), relief="flat", bd=4,
                highlightbackground=t.get("border"), highlightthickness=1,
            )
            entry.insert(0, defaults.get(field, ""))
            entry.pack(fill="x", pady=(Spacing.XS, 0))
            entries[field] = entry

        btn_frame = tk.Frame(dlg, bg=t.get("surface"))
        btn_frame.pack(fill="x", padx=pad, pady=(Spacing.XL, pad))

        cancel_btn = ModernButton(
            btn_frame, text="Cancel", command=dlg.destroy,
            color="secondary", height=34,
        )
        cancel_btn.pack(side="right", padx=(Spacing.SM, 0))

        save_btn = ModernButton(
            btn_frame, text="Save",
            command=lambda: self._update_student(student, entries, dlg),
            color="primary", height=34,
        )
        save_btn.pack(side="right")

    def _update_student(self, student: dict, entries: dict, dialog: tk.Toplevel):
        """Apply edits to student record."""
        name = entries["name"].get().strip() or None
        class_name = entries["class_name"].get().strip() or None
        section = entries["section"].get().strip() or None

        try:
            from database.student_repository import update_student
            update_student(
                student["id"], name=name,
                class_name=class_name, section=section,
            )
            dialog.destroy()
            messagebox.showinfo("Success", "Student updated successfully.")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error",
                                 f"Could not update student:\n{exc}",
                                 parent=dialog)

    # ── Deactivate ─────────────────────────────────────────────────────

    def _deactivate(self, student: dict):
        """Deactivate (soft-delete) a student after confirmation."""
        confirm = messagebox.askyesno(
            "Confirm Deactivation",
            f"Deactivate student '{student.get('name', '')}'?\n"
            "They will not appear in active recognition.",
        )
        if not confirm:
            return

        try:
            from database.student_repository import deactivate_student
            deactivate_student(student["id"])
            self._hide_detail_panel()
            messagebox.showinfo("Success", "Student deactivated.")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error", f"Could not deactivate:\n{exc}")

    # ── Data Loading ───────────────────────────────────────────────────

    def _load_students(self) -> list[dict]:
        """
        Fetch all students from the database and attach embedding counts.

        Returns
        -------
        list[dict]
            Each dict has standard student fields plus 'embeddings' count.
        """
        try:
            from database.student_repository import get_all_students
            from database.embedding_repository import get_embedding_count

            students = get_all_students(active_only=False)

            for s in students:
                try:
                    s["embeddings"] = get_embedding_count(s["id"])
                except Exception:
                    s["embeddings"] = 0

            return students
        except Exception as exc:
            messagebox.showerror("Database Error",
                                 f"Could not load students:\n{exc}")
            return []

    # ── Public API ─────────────────────────────────────────────────────

    def refresh(self):
        """Reload student data from the database and update the table."""
        students = self._load_students()
        self._table.load_data(students)
        self._hide_detail_panel()
        self._selected_student = None
