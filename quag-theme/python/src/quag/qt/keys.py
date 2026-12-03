"""Qt key events → the key names keymaps are written in ("↑", "ctrl+k", "?", "pgdn"), the same names as the
Rust, Textual and Solid apps, so one keymap reads the same everywhere."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

K = Qt.Key
_NAMES = {
    K.Key_Up: "↑", K.Key_Down: "↓", K.Key_Left: "←", K.Key_Right: "→", K.Key_Escape: "esc",
    K.Key_Return: "enter", K.Key_Enter: "enter", K.Key_Tab: "tab", K.Key_Backtab: "tab", K.Key_Space: "space",
    K.Key_Home: "home", K.Key_End: "end", K.Key_PageUp: "pgup", K.Key_PageDown: "pgdn",
    K.Key_Delete: "del", K.Key_Backspace: "backspace", K.Key_Insert: "ins",
    **{getattr(K, f"Key_F{i}"): f"f{i}" for i in range(1, 13)},
}


def key_name(event: QKeyEvent) -> str:
    """The keymap name of a key event ("" for a lone modifier)."""
    key, mods = event.key(), event.modifiers()
    ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
    alt = bool(mods & Qt.KeyboardModifier.AltModifier)
    shift = bool(mods & Qt.KeyboardModifier.ShiftModifier) or key == K.Key_Backtab
    prefix = ("ctrl+" if ctrl else "") + ("alt+" if alt else "")
    if key in _NAMES:
        return prefix + ("shift+" if shift else "") + _NAMES[key]
    if (ctrl or alt) and K.Key_A <= key <= K.Key_Z:
        return prefix + ("shift+" if shift else "") + chr(key).lower()
    text = event.text()
    if len(text) == 1 and text.isprintable():
        return prefix + text
    return ""
