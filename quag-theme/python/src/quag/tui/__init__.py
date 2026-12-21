"""Quag parts for Textual (terminal apps): `pip install "quag[tui]"`.

    from quag.tui import QuagApp, QuagPage
    from quag.core import Binding, Keymap
    from quag.keys import COMMANDS, HELP, BACK

A page has ONE keymap: the status bar hints, the `?` help and the Ctrl K palette all read it, and a key runs its
binding's action (`action_<id>` on the page). Colors come from the core palette only (quag.tui.theme).
"""
from .keys import key_name
from .screens import (BACK, COMMANDS, HELP, CommandPalette, ConfirmChoices, ConfirmDialog, ContextMenu, HelpOverlay,
                      MenuItem, QuagApp, QuagPage, toast)
from .widgets import (AppHeader, ButtonRow, EmptyState, QButton, QList, QSelectList, QTable, SmoothProgress, Spinner,
                      StatusBar, StepProgress, rows, status_text)

__all__ = [
    "QuagApp", "QuagPage", "COMMANDS", "HELP", "BACK", "HelpOverlay", "CommandPalette", "ConfirmDialog", "toast",
    "ConfirmChoices", "MenuItem", "ContextMenu",
    "AppHeader", "StatusBar", "QButton", "ButtonRow", "QList", "QSelectList", "QTable", "SmoothProgress", "StepProgress",
    "Spinner", "EmptyState", "status_text", "rows", "key_name",
]
