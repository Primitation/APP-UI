"""Quag parts for Qt / PySide6 (desktop apps): `pip install "quag[qt]"`.

    from quag.qt import QuagPage, run
    from quag.core import Binding, Keymap
    from quag.keys import COMMANDS, HELP, BACK

A page has ONE keymap: the status bar hints, the `?` help and the Ctrl K palette all read it, and a key runs its
binding's action (`action_<id>` on the page). Colors come from the core palette only (quag.qt.theme).
"""
from . import theme
from .keys import key_name
from .page import (CommandPalette, ConfirmChoices, ConfirmDialog, HelpOverlay, Overlay, QuagPage, QuagWindow,
                   application, context_menu, run, toast)
from .widgets import (Button, ButtonRow, EmptyState, List, Progress, Spinner, StatusBar, StepProgress, Table, TopBar,
                      kbd, label, status_label)

__all__ = [
    "theme", "key_name", "QuagPage", "QuagWindow", "Overlay", "HelpOverlay", "CommandPalette", "ConfirmDialog",
    "ConfirmChoices", "context_menu",
    "toast", "application", "run", "Button", "ButtonRow", "List", "Table", "Progress", "StepProgress", "Spinner",
    "EmptyState", "TopBar", "StatusBar", "kbd", "label", "status_label",
]
