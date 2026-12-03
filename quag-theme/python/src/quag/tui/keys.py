"""Textual key events → the key names keymaps are written in ("↑", "ctrl+k", "?", "pgdn"), the same names as
the Rust and Solid apps, so one keymap reads the same everywhere."""
from __future__ import annotations

from textual import events

_NAMES = {
    "up": "↑", "down": "↓", "left": "←", "right": "→",
    "escape": "esc", "enter": "enter", "tab": "tab", "space": "space",
    "home": "home", "end": "end", "pageup": "pgup", "pagedown": "pgdn",
    "delete": "del", "backspace": "backspace", "insert": "ins",
}


def key_name(event: events.Key) -> str:
    """The keymap name of a key event."""
    key = event.key
    mods, _, base = key.rpartition("+")
    if base in _NAMES:
        return f"{mods}+{_NAMES[base]}" if mods else _NAMES[base]
    if not mods and event.character and event.character.isprintable() and len(event.character) == 1:
        return event.character
    return key
