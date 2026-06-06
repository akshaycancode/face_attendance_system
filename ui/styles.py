"""
ui/styles.py
============
Apply theme tokens to all ttk widgets.
Creates custom ttk styles for the entire application.
Call configure_styles(root) once at startup.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import tkinter as tk
from tkinter import ttk
from ui.theme import ThemeManager, Fonts, Spacing


def configure_styles(root: tk.Tk) -> ttk.Style:
    """Configure all ttk styles using current theme tokens."""
    theme = ThemeManager()
    style = ttk.Style(root)

    # Use clam as base — most customizable cross-platform
    style.theme_use("clam")

    # ── Base TFrame ─────────────────────────────────────────────────────
    style.configure("TFrame", background=theme.get("bg"))
    style.configure("Card.TFrame", background=theme.get("surface"))
    style.configure("Sidebar.TFrame", background=theme.get("sidebar_bg"))
    style.configure("Navbar.TFrame", background=theme.get("navbar_bg"))
    style.configure("Surface.TFrame", background=theme.get("surface"))

    # ── TLabel ──────────────────────────────────────────────────────────
    style.configure("TLabel",
                    background=theme.get("bg"),
                    foreground=theme.get("text"),
                    font=Fonts.BODY)

    style.configure("Card.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    font=Fonts.BODY)

    style.configure("Title.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    font=Fonts.TITLE_MD)

    style.configure("PageTitle.TLabel",
                    background=theme.get("bg"),
                    foreground=theme.get("text"),
                    font=Fonts.TITLE_LG)

    style.configure("Subtitle.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.BODY_SM)

    style.configure("Muted.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text_muted"),
                    font=Fonts.BODY_XS)

    style.configure("StatValue.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    font=Fonts.STAT_VALUE)

    style.configure("StatLabel.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.STAT_LABEL)

    style.configure("Success.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("success_text"),
                    font=Fonts.BODY_SM)

    style.configure("Danger.TLabel",
                    background=theme.get("surface"),
                    foreground=theme.get("danger_text"),
                    font=Fonts.BODY_SM)

    style.configure("NavItem.TLabel",
                    background=theme.get("sidebar_bg"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.NAV_ITEM)

    style.configure("NavItemActive.TLabel",
                    background=theme.get("primary_light"),
                    foreground=theme.get("primary"),
                    font=Fonts.NAV_ITEM_ACTIVE)

    style.configure("Clock.TLabel",
                    background=theme.get("navbar_bg"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.CLOCK)

    style.configure("Badge.TLabel",
                    font=Fonts.BADGE)

    # ── TButton ─────────────────────────────────────────────────────────
    style.configure("TButton",
                    background=theme.get("primary"),
                    foreground=theme.get("primary_text"),
                    font=Fonts.BUTTON,
                    padding=(Spacing.LG, Spacing.SM),
                    borderwidth=0,
                    focuscolor="none")
    style.map("TButton",
              background=[("active", theme.get("primary_hover")),
                          ("disabled", theme.get("border"))],
              foreground=[("disabled", theme.get("text_muted"))])

    style.configure("Secondary.TButton",
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    font=Fonts.BUTTON,
                    padding=(Spacing.LG, Spacing.SM),
                    borderwidth=1)
    style.map("Secondary.TButton",
              background=[("active", theme.get("bg"))])

    style.configure("Success.TButton",
                    background=theme.get("success"),
                    foreground=theme.get("text_white"),
                    font=Fonts.BUTTON,
                    padding=(Spacing.LG, Spacing.SM))

    style.configure("Danger.TButton",
                    background=theme.get("danger"),
                    foreground=theme.get("text_white"),
                    font=Fonts.BUTTON,
                    padding=(Spacing.LG, Spacing.SM))

    # ── TEntry ──────────────────────────────────────────────────────────
    style.configure("TEntry",
                    fieldbackground=theme.get("input_bg"),
                    foreground=theme.get("text"),
                    font=Fonts.INPUT,
                    borderwidth=1,
                    padding=Spacing.SM)
    style.map("TEntry",
              bordercolor=[("focus", theme.get("border_focus")),
                           ("!focus", theme.get("border"))])

    # ── TCombobox ───────────────────────────────────────────────────────
    style.configure("TCombobox",
                    fieldbackground=theme.get("input_bg"),
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    font=Fonts.INPUT,
                    padding=Spacing.SM)

    # ── Treeview ────────────────────────────────────────────────────────
    style.configure("Treeview",
                    background=theme.get("surface"),
                    foreground=theme.get("text"),
                    fieldbackground=theme.get("surface"),
                    font=Fonts.BODY,
                    rowheight=36,
                    borderwidth=0)
    style.configure("Treeview.Heading",
                    background=theme.get("bg"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.TITLE_SM,
                    borderwidth=0,
                    padding=(Spacing.SM, Spacing.SM))
    style.map("Treeview",
              background=[("selected", theme.get("primary_light"))],
              foreground=[("selected", theme.get("primary"))])

    # ── TProgressbar ────────────────────────────────────────────────────
    style.configure("TProgressbar",
                    background=theme.get("primary"),
                    troughcolor=theme.get("confidence_bg"),
                    borderwidth=0,
                    thickness=8)

    style.configure("Success.Horizontal.TProgressbar",
                    background=theme.get("success"),
                    troughcolor=theme.get("confidence_bg"))

    # ── TSeparator ──────────────────────────────────────────────────────
    style.configure("TSeparator",
                    background=theme.get("border"))

    # ── TScale ──────────────────────────────────────────────────────────
    style.configure("TScale",
                    background=theme.get("surface"),
                    troughcolor=theme.get("confidence_bg"))

    # ── TNotebook ───────────────────────────────────────────────────────
    style.configure("TNotebook",
                    background=theme.get("bg"),
                    borderwidth=0)
    style.configure("TNotebook.Tab",
                    background=theme.get("surface"),
                    foreground=theme.get("text_secondary"),
                    font=Fonts.BODY,
                    padding=(Spacing.LG, Spacing.SM))
    style.map("TNotebook.Tab",
              background=[("selected", theme.get("surface"))],
              foreground=[("selected", theme.get("primary"))])

    # ── Scrollbar ───────────────────────────────────────────────────────
    style.configure("TScrollbar",
                    background=theme.get("border"),
                    troughcolor=theme.get("bg"),
                    borderwidth=0,
                    arrowsize=0)

    return style


def refresh_styles(root: tk.Tk) -> None:
    """Re-apply styles after a theme change."""
    configure_styles(root)
