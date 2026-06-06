"""
ui/pages/enrollment_page.py
==============================
GUI enrollment page — capture face samples via camera for a student.

Three-panel layout: student form (left), camera preview (center),
capture controls with progress (right). Drives EnrollmentSession from
core.enrollment_engine with non-blocking .after() camera polling.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import tkinter as tk
from tkinter import ttk, messagebox
from ui.theme import ThemeManager, Fonts, Spacing
from ui.widgets.camera_widget import CameraWidget
from ui.widgets.modern_button import ModernButton


class EnrollmentPage(ttk.Frame):
    """
    GUI enrollment page.

    Layout
    ------
    - Left panel: Student form (roll_no, name, class, section) OR search existing
    - Center: Camera preview (CameraWidget)
    - Right: Capture controls + progress bar + quality indicator + status
    """

    REQUIRED_SAMPLES = 5

    def __init__(self, parent, **kwargs):
        self._theme = ThemeManager()
        super().__init__(parent, style="TFrame", **kwargs)

        # State
        self._session = None
        self._camera_mgr = None
        self._current_frame = None
        self._model_loaded = False
        self._polling = False

        self._build_ui()

    # ── UI Construction ────────────────────────────────────────────────

    def _build_ui(self):
        """Build the full three-panel layout."""
        t = self._theme

        # ── Title bar ──────────────────────────────────────────────────
        title_bar = tk.Frame(self, bg=t.get("bg"))
        title_bar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XXL, Spacing.MD))

        tk.Label(
            title_bar, text="Face Enrollment", font=Fonts.TITLE_XL,
            fg=t.get("text"), bg=t.get("bg"),
        ).pack(side="left")

        # ── Content area — 3 columns ──────────────────────────────────
        content = tk.Frame(self, bg=t.get("bg"))
        content.pack(fill="both", expand=True, padx=Spacing.XXL,
                     pady=(0, Spacing.XXL))
        content.columnconfigure(0, weight=1, minsize=260)
        content.columnconfigure(1, weight=3)
        content.columnconfigure(2, weight=1, minsize=240)

        # ── Left panel: Student form ──────────────────────────────────
        left = tk.Frame(content, bg=t.get("surface"),
                        highlightbackground=t.get("border"),
                        highlightthickness=1)
        left.grid(row=0, column=0, sticky="nsew",
                  padx=(0, Spacing.SM), pady=0)

        pad = Spacing.CARD_PAD

        tk.Label(
            left, text="Student Info", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.SM), anchor="w")

        ttk.Separator(left, orient="horizontal").pack(
            fill="x", padx=pad, pady=(0, Spacing.MD))

        # Mode selector: New or Existing
        mode_frame = tk.Frame(left, bg=t.get("surface"))
        mode_frame.pack(fill="x", padx=pad, pady=(0, Spacing.MD))

        self._mode_var = tk.StringVar(value="new")
        tk.Radiobutton(
            mode_frame, text="New Student", variable=self._mode_var,
            value="new", font=Fonts.BODY_SM, fg=t.get("text"),
            bg=t.get("surface"), selectcolor=t.get("input_bg"),
            activebackground=t.get("surface"),
            command=self._toggle_mode,
        ).pack(side="left")
        tk.Radiobutton(
            mode_frame, text="Existing", variable=self._mode_var,
            value="existing", font=Fonts.BODY_SM, fg=t.get("text"),
            bg=t.get("surface"), selectcolor=t.get("input_bg"),
            activebackground=t.get("surface"),
            command=self._toggle_mode,
        ).pack(side="left", padx=(Spacing.MD, 0))

        # New student form fields
        self._form_frame = tk.Frame(left, bg=t.get("surface"))
        self._form_frame.pack(fill="x", padx=pad, pady=0)

        self._entries = {}
        for field, label in [("roll_no", "Roll No *"),
                             ("name", "Name *"),
                             ("class_name", "Class"),
                             ("section", "Section")]:
            tk.Label(
                self._form_frame, text=label, font=Fonts.BODY_SM,
                fg=t.get("text_secondary"), bg=t.get("surface"),
            ).pack(anchor="w", pady=(Spacing.XS, 0))

            entry = tk.Entry(
                self._form_frame, font=Fonts.INPUT, fg=t.get("text"),
                bg=t.get("input_bg"), relief="flat", bd=4,
                highlightbackground=t.get("border"), highlightthickness=1,
            )
            entry.pack(fill="x", pady=(Spacing.XS, 0))
            self._entries[field] = entry

        # Existing student search
        self._search_frame = tk.Frame(left, bg=t.get("surface"))
        # (initially hidden — shown when mode is "existing")

        tk.Label(
            self._search_frame, text="Search by Roll No",
            font=Fonts.BODY_SM, fg=t.get("text_secondary"),
            bg=t.get("surface"),
        ).pack(anchor="w", pady=(Spacing.XS, 0))

        self._search_var = tk.StringVar()
        search_entry = tk.Entry(
            self._search_frame, textvariable=self._search_var,
            font=Fonts.INPUT, fg=t.get("text"), bg=t.get("input_bg"),
            relief="flat", bd=4,
            highlightbackground=t.get("border"), highlightthickness=1,
        )
        search_entry.pack(fill="x", pady=(Spacing.XS, Spacing.SM))

        search_btn = ModernButton(
            self._search_frame, text="Find", color="secondary", height=30,
            command=self._search_student,
        )
        search_btn.pack(anchor="w")

        self._search_result_label = tk.Label(
            self._search_frame, text="", font=Fonts.BODY_SM,
            fg=t.get("text_muted"), bg=t.get("surface"),
            wraplength=220, justify="left",
        )
        self._search_result_label.pack(anchor="w", pady=(Spacing.SM, 0))

        # Start enrollment button
        self._start_btn = ModernButton(
            left, text="Start Enrollment", color="primary", height=38,
            command=self._start_enrollment,
        )
        self._start_btn.pack(fill="x", padx=pad, pady=(Spacing.XL, pad))

        # ── Center: Camera preview ────────────────────────────────────
        self._camera_widget = CameraWidget(
            content, frame_source=self._get_frame,
            refresh_ms=33, show_overlay=True,
            title="Enrollment Camera",
        )
        self._camera_widget.grid(row=0, column=1, sticky="nsew",
                                 padx=Spacing.SM, pady=0)

        # ── Right panel: Capture controls ─────────────────────────────
        right = tk.Frame(content, bg=t.get("surface"),
                         highlightbackground=t.get("border"),
                         highlightthickness=1)
        right.grid(row=0, column=2, sticky="nsew",
                   padx=(Spacing.SM, 0), pady=0)

        tk.Label(
            right, text="Capture Controls", font=Fonts.TITLE_MD,
            fg=t.get("text"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(pad, Spacing.SM), anchor="w")

        ttk.Separator(right, orient="horizontal").pack(
            fill="x", padx=pad, pady=(0, Spacing.MD))

        # Large capture button (touchscreen friendly)
        self._capture_btn = ModernButton(
            right, text="📸  Capture", color="success",
            height=60, width=200,
            command=self._capture,
        )
        self._capture_btn.pack(padx=pad, pady=Spacing.MD)

        # Progress bar
        tk.Label(
            right, text="Progress", font=Fonts.BODY_SM,
            fg=t.get("text_secondary"), bg=t.get("surface"),
        ).pack(padx=pad, anchor="w")

        self._progress_var = tk.DoubleVar(value=0)
        self._progress_bar = ttk.Progressbar(
            right, variable=self._progress_var,
            maximum=self.REQUIRED_SAMPLES, length=200,
        )
        self._progress_bar.pack(fill="x", padx=pad, pady=(Spacing.XS, Spacing.SM))

        self._progress_label = tk.Label(
            right, text="0 / 5 samples", font=Fonts.BODY,
            fg=t.get("text"), bg=t.get("surface"),
        )
        self._progress_label.pack(padx=pad, anchor="w")

        # Quality indicator
        tk.Label(
            right, text="Quality", font=Fonts.BODY_SM,
            fg=t.get("text_secondary"), bg=t.get("surface"),
        ).pack(padx=pad, pady=(Spacing.LG, 0), anchor="w")

        self._quality_label = tk.Label(
            right, text="—", font=Fonts.TITLE_SM,
            fg=t.get("text_muted"), bg=t.get("surface"),
        )
        self._quality_label.pack(padx=pad, anchor="w", pady=(Spacing.XS, 0))

        # Status messages
        ttk.Separator(right, orient="horizontal").pack(
            fill="x", padx=pad, pady=Spacing.LG)

        self._status_label = tk.Label(
            right, text="Ready. Fill student info and press Start.",
            font=Fonts.BODY_SM, fg=t.get("text_muted"),
            bg=t.get("surface"), wraplength=200, justify="left",
        )
        self._status_label.pack(padx=pad, anchor="w", pady=(0, Spacing.MD))

        # Finish / Cancel buttons
        self._finish_btn = ModernButton(
            right, text="Finish", color="primary", height=34,
            command=self._finish,
        )
        self._finish_btn.pack(fill="x", padx=pad, pady=(Spacing.SM, 0))

        self._cancel_btn = ModernButton(
            right, text="Cancel", color="danger", height=34,
            command=self._cancel,
        )
        self._cancel_btn.pack(fill="x", padx=pad, pady=(Spacing.SM, pad))

    # ── Mode Toggle ────────────────────────────────────────────────────

    def _toggle_mode(self):
        """Switch between new-student form and existing-student search."""
        if self._mode_var.get() == "new":
            self._search_frame.pack_forget()
            self._form_frame.pack(fill="x",
                                  padx=Spacing.CARD_PAD, pady=0)
        else:
            self._form_frame.pack_forget()
            self._search_frame.pack(fill="x",
                                    padx=Spacing.CARD_PAD, pady=0)

    def _search_student(self):
        """Look up an existing student by roll number."""
        roll = self._search_var.get().strip()
        if not roll:
            self._search_result_label.configure(
                text="Enter a roll number.", fg=self._theme.get("warning_text"))
            return

        try:
            from database.student_repository import get_student_by_roll
            student = get_student_by_roll(roll)

            if student:
                self._found_student = student
                self._search_result_label.configure(
                    text=(f"Found: {student['name']}\n"
                          f"Class: {student.get('class_name', '-')}, "
                          f"Section: {student.get('section', '-')}"),
                    fg=self._theme.get("success_text"),
                )
            else:
                self._found_student = None
                self._search_result_label.configure(
                    text="No student found with this roll number.",
                    fg=self._theme.get("danger_text"),
                )
        except Exception as exc:
            self._search_result_label.configure(
                text=f"Error: {exc}", fg=self._theme.get("danger_text"))

    # ── Frame Source ───────────────────────────────────────────────────

    def _get_frame(self):
        """
        Frame source callable for CameraWidget.
        Returns the latest processed frame from the enrollment session.
        """
        return self._current_frame

    # ── Enrollment Lifecycle ───────────────────────────────────────────

    def _start_enrollment(self):
        """
        Begin the enrollment process.

        Resolves student info (new or existing), initialises the face model,
        creates a CameraManager and EnrollmentSession, then starts camera polling.
        """
        t = self._theme

        # Resolve student
        if self._mode_var.get() == "new":
            roll_no = self._entries["roll_no"].get().strip()
            name = self._entries["name"].get().strip()
            class_name = self._entries["class_name"].get().strip() or None
            section = self._entries["section"].get().strip() or None

            if not roll_no or not name:
                messagebox.showwarning("Validation",
                                       "Roll No and Name are required.")
                return

            # Add or fetch existing student
            try:
                from database.student_repository import (
                    add_student, get_student_by_roll,
                )
                existing = get_student_by_roll(roll_no)
                if existing:
                    student = existing
                else:
                    sid = add_student(roll_no, name, class_name, section)
                    student = {"id": sid, "roll_no": roll_no, "name": name}
            except Exception as exc:
                messagebox.showerror("Error", f"Could not add student:\n{exc}")
                return
        else:
            student = getattr(self, "_found_student", None)
            if not student:
                messagebox.showwarning("Validation",
                                       "Search for an existing student first.")
                return

        self._set_status("Initializing face model...", "text_secondary")

        # Load model in the background to avoid blocking
        self.after(50, lambda: self._init_model_and_start(student))

    def _init_model_and_start(self, student: dict):
        """Load face model (if needed) then start camera + session."""
        t = self._theme

        if not self._model_loaded:
            try:
                from core.face_model import initialize
                initialize()
                self._model_loaded = True
            except Exception as exc:
                self._set_status(f"Model load failed: {exc}", "danger_text")
                messagebox.showerror("Model Error",
                                     f"Could not load face model:\n{exc}")
                return

        # Create camera manager
        try:
            from core.camera_manager import CameraManager
            self._camera_mgr = CameraManager()
            started = self._camera_mgr.start()
            if not started:
                self._set_status("Camera failed to start.", "danger_text")
                messagebox.showerror("Camera Error",
                                     "Could not start camera.")
                return
        except Exception as exc:
            self._set_status(f"Camera error: {exc}", "danger_text")
            return

        # Create enrollment session
        try:
            from core.enrollment_engine import EnrollmentSession
            self._session = EnrollmentSession(
                student_id=student["id"],
                roll_no=student["roll_no"],
                name=student["name"],
                sample_count=self.REQUIRED_SAMPLES,
            )
            self._session.start()
        except Exception as exc:
            self._set_status(f"Session error: {exc}", "danger_text")
            return

        # Reset progress
        self._progress_var.set(0)
        self._progress_label.configure(
            text=f"0 / {self.REQUIRED_SAMPLES} samples")
        self._quality_label.configure(text="—",
                                      fg=t.get("text_muted"))
        self._set_status(
            f"Enrolling: {student['name']} ({student['roll_no']})\n"
            "Position face in camera and press Capture.",
            "primary",
        )

        # Start camera polling
        self._camera_widget.start()
        self._polling = True
        self._poll_camera()

    def _poll_camera(self):
        """Non-blocking camera polling loop via .after()."""
        if not self._polling or self._camera_mgr is None:
            return

        try:
            ret, frame = self._camera_mgr.read()
            if ret and frame is not None and self._session is not None:
                info = self._session.process_frame(frame)
                self._current_frame = info.get("display_frame")

                # Update quality indicator
                det_score = info.get("det_score", 0.0)
                status = info.get("status", "no_face")
                t = self._theme

                if status == "ready":
                    if det_score >= 0.8:
                        self._quality_label.configure(
                            text=f"Excellent ({det_score:.2f})",
                            fg=t.get("success_text"),
                        )
                    elif det_score >= 0.5:
                        self._quality_label.configure(
                            text=f"Good ({det_score:.2f})",
                            fg=t.get("warning_text"),
                        )
                    else:
                        self._quality_label.configure(
                            text=f"Low ({det_score:.2f})",
                            fg=t.get("danger_text"),
                        )
                elif status == "no_face":
                    self._quality_label.configure(
                        text="No face", fg=t.get("text_muted"))
                elif status == "multiple_faces":
                    self._quality_label.configure(
                        text="Multiple faces!", fg=t.get("danger_text"))
            else:
                self._current_frame = None
        except Exception:
            self._current_frame = None

        if self._polling:
            self.after(50, self._poll_camera)

    # ── Capture ────────────────────────────────────────────────────────

    def _capture(self):
        """Capture a face sample from the current frame."""
        if self._session is None:
            self._set_status("Start enrollment first.", "warning_text")
            return

        if self._camera_mgr is None:
            self._set_status("Camera not available.", "danger_text")
            return

        # Read a fresh frame for capture
        try:
            ret, frame = self._camera_mgr.read()
            if not ret or frame is None:
                self._set_status("No frame available.", "danger_text")
                return

            result = self._session.capture(frame)

            if result["success"]:
                count = result["captured_count"]
                self._progress_var.set(count)
                self._progress_label.configure(
                    text=f"{count} / {self.REQUIRED_SAMPLES} samples")
                self._set_status(result["message"], "success_text")

                if self._session.is_complete:
                    self._set_status(
                        "All samples captured! Press Finish to complete.",
                        "success",
                    )
            else:
                self._set_status(result["message"], "warning_text")

        except Exception as exc:
            self._set_status(f"Capture error: {exc}", "danger_text")

    # ── Finish / Cancel ────────────────────────────────────────────────

    def _finish(self):
        """Finalize the enrollment session."""
        if self._session is None:
            self._set_status("No active session.", "text_muted")
            return

        try:
            summary = self._session.finish()
            self._stop_camera()

            msg = (f"Enrollment complete for {summary['name']}!\n"
                   f"Captured: {summary['captured']} samples\n"
                   f"Total embeddings: {summary['total_embeddings']}")
            self._set_status(msg, "success_text")
            messagebox.showinfo("Enrollment Complete", msg)

        except Exception as exc:
            self._set_status(f"Finish error: {exc}", "danger_text")
        finally:
            self._session = None

    def _cancel(self):
        """Cancel the current enrollment session."""
        if self._session:
            self._session.cancel()

        self._stop_camera()
        self._session = None
        self._progress_var.set(0)
        self._progress_label.configure(
            text=f"0 / {self.REQUIRED_SAMPLES} samples")
        self._quality_label.configure(text="—",
                                      fg=self._theme.get("text_muted"))
        self._set_status("Enrollment cancelled.", "text_muted")

    def _stop_camera(self):
        """Stop camera polling and release resources."""
        self._polling = False
        self._camera_widget.stop()
        self._current_frame = None

        if self._camera_mgr:
            try:
                self._camera_mgr.stop()
            except Exception:
                pass
            self._camera_mgr = None

    # ── Helpers ────────────────────────────────────────────────────────

    def _set_status(self, text: str, color_key: str = "text_muted"):
        """Update the status label with coloured text."""
        self._status_label.configure(
            text=text, fg=self._theme.get(color_key))

    # ── Public API ─────────────────────────────────────────────────────

    def refresh(self):
        """Reset the enrollment page to its initial state."""
        self._cancel()
