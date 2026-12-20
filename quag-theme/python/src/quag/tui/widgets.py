"""Quag parts for Textual: the frame (header, status bar), buttons, lists, tables, progress, spinner, empty
state. Logic (widths, progress math, button rows, formats) comes from the shared core."""
from __future__ import annotations

import time
from typing import Iterable, Sequence

from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, DataTable, ListView, Static

from .. import core, glyph as G
from ..core import ActionButton, Keymap, Status
from . import theme as T
from .keys import key_name


class AppHeader(Static):
    """`◆ app  screen` at the top."""

    def __init__(self, app_name: str, screen_name: str = "", **kw) -> None:
        super().__init__(**kw)
        self.app_name, self.screen_name = app_name, screen_name

    def render(self) -> Text:
        t = Text.assemble((f"{G.APP_MARK} {self.app_name}", T.TITLE))
        if self.screen_name:
            t.append(f"  {self.screen_name}", T.LABEL)
        return t


class StatusBar(Static):
    """Key hints from the page's keymap (`key label · key label`), and a status message at the right."""

    message: reactive[str] = reactive("")

    def __init__(self, keymap: Keymap, **kw) -> None:
        super().__init__(**kw)
        self.keymap = keymap

    def render(self) -> Text:
        t = Text()
        for i, (key, hint) in enumerate(self.keymap.hints()):
            if i:
                t.append(f" {G.SEP} ", T.FAINT)
            t.append(key, T.KEY)
            t.append(f" {hint}", T.LABEL)
        if self.message:
            room = max(0, self.size.width - core.width(t.plain) - 2)
            msg = core.truncate(self.message, room)
            t.append(" " * max(1, room - core.width(msg) + 1))
            t.append(msg, T.LABEL)
        return t


class QButton(Button):
    """A one-row button. `kind`: primary (max one per screen), secondary, danger, ghost.
    With keyboard focus it shows `▸` in its left padding (same width), bold and underlined."""

    def __init__(self, label: str, kind: str = "secondary", action: str = "", **kw) -> None:
        super().__init__(f"  {label}  ", **kw)
        self.text, self.kind, self.action_id = label, kind, action
        self.add_class(f"-{kind}")
        # No press flash: Textual ignores presses while it shows, and its timer stops while a dialog covers the
        # page, so the first Enter after closing a dialog did nothing.
        self.active_effect_duration = 0

    def on_focus(self) -> None:
        self.label = f"{G.FOCUS_MARK} {self.text}  "

    def on_blur(self) -> None:
        self.label = f"  {self.text}  "


class ButtonRow(Horizontal):
    """A row of buttons from ONE table of `ActionButton`s (label, action, look). ← → move the focus (stopping
    at the ends), Enter presses: it posts `ButtonRow.Pressed(action)`, which the page runs through the same
    code as the key, so a button and its key can't do different things."""

    class Pressed(Message):
        def __init__(self, action: str) -> None:
            super().__init__()
            self.action = action

    def __init__(self, buttons: Sequence[ActionButton], **kw) -> None:
        super().__init__(**kw)
        self.table = core.ButtonRow(buttons)

    def compose(self) -> ComposeResult:
        for b in self.table.buttons:
            yield QButton(b.label, b.kind, b.action)

    @property
    def focused_index(self) -> int:
        for i, b in enumerate(self.query(QButton)):
            if b.has_focus:
                return i
        return 0

    def on_key(self, event: events.Key) -> None:
        name = key_name(event)
        if name in ("←", "→"):
            i = self.table.step(self.focused_index, name)
            list(self.query(QButton))[i].focus()
            event.stop()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        action = self.table.press(list(self.query(QButton)).index(event.button))
        if action:
            self.post_message(self.Pressed(action))


class QList(ListView):
    """A list; the selected row of the focused list is Quag Hi bold on Raised with a ▌ marker."""


class QTable(DataTable):
    """A table in the Quag look: Muted bold headers, the cursor row highlighted only when focused."""

    def __init__(self, **kw) -> None:
        kw.setdefault("cursor_type", "row")
        kw.setdefault("zebra_stripes", False)
        super().__init__(**kw)


class SmoothProgress(Widget):
    """Fills in eighths of a cell (`█████▋`), Quag on a Surface track. For things that move by small amounts."""

    fraction: reactive[float] = reactive(0.0)

    def __init__(self, fraction: float = 0.0, **kw) -> None:
        super().__init__(**kw)
        self.fraction = fraction

    def render(self) -> Text:
        w = self.size.width
        e = core.progress_eighths(self.fraction, w)
        fill = G.EIGHTHS_RIGHT[8] * (e // core.EIGHTHS) + G.EIGHTHS_RIGHT[e % core.EIGHTHS]
        used = e // core.EIGHTHS + (1 if e % core.EIGHTHS else 0)
        return Text.assemble((fill, f"{T.ACCENT} on {T.SURFACE}"), (" " * max(0, w - used), f"on {T.SURFACE}"))


class StepProgress(Widget):
    """One segment per step (`━━━━ ━━━━ ━━╸─ ──── ────`): done steps full, the current one filling with its
    own progress, a failed step in Err. Say the step beside it: `Step 3 of 5 · Migrate`."""

    done: reactive[int] = reactive(0)
    current: reactive[float] = reactive(0.0)
    failed: reactive[bool] = reactive(False)

    def __init__(self, total: int, done: int = 0, current: float = 0.0, failed: bool = False, **kw) -> None:
        super().__init__(**kw)
        self.total = total
        self.done, self.current, self.failed = done, current, failed

    def render(self) -> Text:
        t = Text()
        x = 0
        for i, (sx, w) in enumerate(core.step_segments(self.total, self.size.width)):
            t.append(" " * (sx - x))
            h = core.step_halves(i, self.done, self.current, w)
            full, half = h // 2, h % 2
            style = T.STATUS["ERR"] if self.failed and i == self.done else T.ACCENT
            t.append(G.LINE_FULL * full + G.LINE_HALF * half, style)
            t.append(G.LINE_TRACK * (w - full - half), T.TRACK)
            x = sx + w
        return t


class Spinner(Widget):
    """`⠋ Loading…`: a Quag spinner beside Muted text. Turns at one turn per 0.8 s, from a clock (not redraws)."""

    def __init__(self, label: str = "", **kw) -> None:
        super().__init__(**kw)
        self.label = label
        self._start = time.monotonic()

    def on_mount(self) -> None:
        self.set_interval(core.TICK_MS / 1000, self.refresh)

    def render(self) -> Text:
        tick = core.ticks(int((time.monotonic() - self._start) * 1000))
        return Text.assemble((core.spinner(tick), T.ACCENT), (f" {self.label}" if self.label else "", T.LABEL))

    def get_content_width(self, container, viewport) -> int:
        return 1 + (1 + core.width(self.label) if self.label else 0)


class EmptyState(Static):
    """Centered Muted sentence and one Quag action hint: `Nothing here yet.` / `Press N to add a task.`"""

    def __init__(self, message: str, hint: str = "", key: str = "", **kw) -> None:
        super().__init__(**kw)
        self.message, self.hint, self.key = message, hint, key

    def render(self) -> Text:
        t = Text(self.message, T.LABEL, justify="center")
        if self.hint:
            t.append("\n")
            if self.key and self.key in self.hint:
                before, _, after = self.hint.partition(self.key)
                t.append(before, T.FAINT)
                t.append(self.key, T.KEY)
                t.append(after, T.FAINT)
            else:
                t.append(self.hint, T.FAINT)
        return t


def status_text(text: str, status: Status | None) -> Text:
    """`✓ Saved`: icon + text in the status color (neutral: Muted)."""
    if status is None:
        return Text(text, T.LABEL)
    return Text(f"{status.icon} {text}", T.STATUS[status.name])


def label_dot(i: int | None) -> Text:
    """`●` in label color `i` (people's own marks: put it before the name); no label: a faint `○`."""
    hex_ = core.label_hex(i) if i is not None else ""
    return Text("●", hex_) if hex_ else Text("○", T.FAINT)


def rows(items: Iterable[str]) -> list:
    """ListItems for a QList from plain strings."""
    from textual.widgets import Label, ListItem

    return [ListItem(Label(s)) for s in items]
