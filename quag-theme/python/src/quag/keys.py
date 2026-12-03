"""The keys every page has (STRUCTURE.md §7.2b). Put them in the page's keymap so the hints and the help list
them; the Textual and Qt pages run them (`action_commands`, `action_help`, `action_back`)."""
from __future__ import annotations

from .core import Binding
from .text import qt


def standard() -> list[Binding]:
    """Ctrl K (commands), ? (help), Esc (back), in the current language."""
    t = qt()
    return [
        Binding("ctrl+k", t.key_commands, t.app_group, hint=t.key_commands, action="commands"),
        Binding("?", t.key_help, t.app_group, hint=t.keys.lower(), action="help"),
        Binding("esc", t.key_back, t.app_group, action="back"),
    ]


COMMANDS, HELP, BACK = standard()
