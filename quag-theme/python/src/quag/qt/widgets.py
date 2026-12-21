"""Quag parts for Qt (PySide6): labels, kbd, buttons and button rows, lists, tables, progress, spinner, empty
state, the top bar and the status bar. They pick their look with a `role` / `kind` / `status` property; the
colors live in `quag.qt.theme` only. Logic (button rows, keymaps, ticks) comes from the shared core."""
from __future__ import annotations

from typing import Sequence

from PySide6.QtCore import QElapsedTimer, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QListWidget,
                               QListWidgetItem, QProgressBar, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from .. import core
from ..core import ActionButton, Keymap, Status
from . import consts as C, theme as T
from .keys import key_name

S = C.SPACE


def label(text: str = "", role: str = "", status: Status | None = None) -> QLabel:
    """A label with a look: role = brand | title | dialog-title | section | muted | faint | kbd."""
    w = QLabel(text)
    if role:
        w.setProperty("role", role)
    if status is not None:
        w.setProperty("status", status.name.lower())
    return w


def kbd(key: str) -> QLabel:
    """`ctrl+k` in a key cap (Gill, mono)."""
    w = label(key, "kbd")
    w.setFont(T.font(mono=True, px=C.KBD_PX))
    return w


def status_label(text: str, status: Status | None) -> QLabel:
    """`✓ Saved`: icon + text in the status color (neutral: Muted). Never color alone."""
    return label(text, "muted") if status is None else label(f"{status.icon} {text}", status=status)


def label_dot(i: int | None) -> QLabel:
    """`●` in label color `i`, to put before the name it marks (no label: a faint `○`). Never color alone."""
    w = QLabel("●" if i is not None and core.label_hex(i) else "○")
    pal = w.palette()
    pal.setColor(w.foregroundRole(), T.label_color(i))
    w.setPalette(pal)
    return w


def row(*widgets: QWidget, spacing: int = S[2], stretch_at: int | None = None) -> QHBoxLayout:
    lay = QHBoxLayout()
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(spacing)
    for i, w in enumerate(widgets):
        if stretch_at == i:
            lay.addStretch(1)
        lay.addWidget(w)
    if stretch_at == len(widgets):
        lay.addStretch(1)
    return lay


class Button(QPushButton):
    """A button: kind = primary (max one per screen) | secondary | danger | ghost. Tab reaches it; Enter and
    Space press it."""

    def __init__(self, text: str, kind: str = "secondary", action: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.kind, self.action = kind, action
        self.setProperty("kind", kind)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoDefault(False)

    def keyPressEvent(self, e) -> None:
        name = key_name(e)
        if name == "enter":
            self.click()
            e.accept()
        elif name in ("←", "→", "↑", "↓"):
            e.ignore()  # the ButtonRow (or the page) moves, not Qt's focus chain
        else:
            super().keyPressEvent(e)


class ButtonRow(QWidget):
    """A row of buttons from ONE table of `ActionButton`s (label, action, look). ← → move the focus between
    them (stopping at the ends), Enter / Space press: it emits `pressed(action)`, which the page runs through the
    same code as the key, so a button and its key can't do different things. A danger button after others gets
    extra room before it."""

    pressed = Signal(str)

    def __init__(self, buttons: Sequence[ActionButton], end: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.table = core.ButtonRow(buttons)
        self.buttons: list[Button] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(S[2])
        if end:
            lay.addStretch(1)
        for i, b in enumerate(self.table.buttons):
            w = Button(b.label, b.kind, b.action)
            w.clicked.connect(lambda _=False, i=i: self._press(i))
            if b.kind == "danger" and i == len(self.table.buttons) - 1 and i > 0:
                lay.addSpacing(S[4] - S[2])
            lay.addWidget(w)
            self.buttons.append(w)
        if not end:
            lay.addStretch(1)

    def focused_index(self) -> int:
        return next((i for i, b in enumerate(self.buttons) if b.hasFocus()), 0)

    def _press(self, i: int) -> None:
        action = self.table.press(i)
        if action:
            self.pressed.emit(action)

    def keyPressEvent(self, e) -> None:
        name = key_name(e)
        if name in ("←", "→") and self.buttons:
            self.buttons[self.table.step(self.focused_index(), name)].setFocus(Qt.FocusReason.TabFocusReason)
            e.accept()
        else:
            super().keyPressEvent(e)


class _PageKeys:
    """Item views jump to the row starting with a typed letter; Quag parts leave letters and Space to the page's
    keymap instead (n = new, ? = help…), and keep the keys they use (↑ ↓, PgUp PgDn, Home End)."""

    def keyPressEvent(self, e) -> None:
        name = key_name(e)
        if (len(name) == 1 and name not in "↑↓←→") or name == "space":
            e.ignore()
        else:
            super().keyPressEvent(e)


class List(_PageKeys, QListWidget):
    """A list: the selected row is Raised with a 3 px Quag bar and Quag Hi text. ↑ ↓ move (the list takes them).
    `multi`: several rows, as in every Quag stack (click one, Ctrl-click adds or removes, Shift-click and Shift ↑ ↓
    take a range, Ctrl A all; Qt's own extended selection follows the same rules)."""

    def __init__(self, items: Sequence[str] = (), parent: QWidget | None = None, multi: bool = False) -> None:
        super().__init__(parent)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection if multi
                              else QAbstractItemView.SelectionMode.SingleSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for s in items:
            self.add(s)
        if self.count():
            self.setCurrentRow(0)

    def row_height(self) -> int:
        """Qt sizes rows without the stylesheet's padding: one line of text + 8 px above and below."""
        return self.fontMetrics().height() + 2 * S[2]

    def picked(self) -> list[int]:
        """The selected rows, in order."""
        return sorted(self.row(i) for i in self.selectedItems())

    def add(self, text: str) -> QListWidgetItem:
        item = QListWidgetItem(text)
        item.setSizeHint(QSize(0, self.row_height()))
        self.addItem(item)
        return item


class Table(_PageKeys, QTableWidget):
    """A table: small Body headers, rows split by a faint line, the whole row selected. Numbers right-aligned."""

    def __init__(self, headers: Sequence[str], rows: Sequence[Sequence[str]] = (), numeric: Sequence[int] = (),
                 parent: QWidget | None = None) -> None:
        super().__init__(0, len(headers), parent)
        self.numeric = set(numeric)
        self.setHorizontalHeaderLabels(list(headers))
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        h = self.horizontalHeader()
        h.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        h.setHighlightSections(False)
        h.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        for c in self.numeric:
            self.horizontalHeaderItem(c).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for r in rows:
            self.add_row(r)

    def add_row(self, cells: Sequence[str]) -> None:
        r = self.rowCount()
        self.insertRow(r)
        for c, text in enumerate(cells):
            item = QTableWidgetItem(text)
            if c in self.numeric:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                item.setFont(T.font(mono=True))
            self.setItem(r, c, item)


class Progress(QProgressBar):
    """A 6 px Quag pill on Raised. `set_fraction` glides one tick (80 ms). Say the number beside it."""

    STEPS = 1000

    def __init__(self, fraction: float = 0.0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setRange(0, self.STEPS)
        self.setTextVisible(False)
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(core.TICK_MS)
        self.setValue(round(max(0.0, min(1.0, fraction)) * self.STEPS))

    @property
    def fraction(self) -> float:
        return self.value() / self.STEPS

    def set_fraction(self, f: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self.value())
        self._anim.setEndValue(round(max(0.0, min(1.0, f)) * self.STEPS))
        self._anim.start()


class StepProgress(QWidget):
    """One pill per step: done steps full, the current one filling with its own progress (Err if it failed).
    Say the step beside it: `Step 3 of 5 · Migrate`."""

    def __init__(self, total: int, done: int = 0, current: float = 0.0, failed: bool = False,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.total, self.done, self.current, self.failed = total, done, current, failed
        self.setFixedHeight(C.PROGRESS_H)

    def set_state(self, done: int, current: float = 0.0, failed: bool = False) -> None:
        self.done, self.current, self.failed = done, current, failed
        self.update()

    def fills(self) -> list[float]:
        """How full each step is (0–1)."""
        return [1.0 if i < self.done else max(0.0, min(1.0, self.current)) if i == self.done else 0.0
                for i in range(self.total)]

    def paintEvent(self, _e) -> None:
        if self.total <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        gap, h, r = S[1], self.height(), self.height() / 2
        w = (self.width() - gap * (self.total - 1)) / self.total
        for i, f in enumerate(self.fills()):
            x = i * (w + gap)
            p.setBrush(T.TRACK)
            p.drawRoundedRect(QRectF(x, 0, w, h), r, r)
            if f > 0:
                p.setBrush(T.FAILED if self.failed and i == self.done else T.ACCENT)
                p.drawRoundedRect(QRectF(x, 0, max(h, w * f), h), r, r)


class Spinner(QWidget):
    """`◌ Loading…`: a Quag arc turning once per 0.8 s (ticks of a clock, not of redraws), Muted text beside it."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._icon = _SpinnerIcon(self._clock, self)
        parts = [self._icon, label(text, "muted")] if text else [self._icon]
        self.setLayout(row(*parts, stretch_at=len(parts)))
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._icon.update)
        self._timer.start(core.TICK_MS)

    def tick(self) -> int:
        return core.ticks(self._clock.elapsed())


class _SpinnerIcon(QWidget):
    def __init__(self, clock: QElapsedTimer, parent: QWidget) -> None:
        super().__init__(parent)
        self._clock = clock
        self.setFixedSize(C.SPINNER_PX, C.SPINNER_PX)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(C.SPINNER_PEN / 2, C.SPINNER_PEN / 2, -C.SPINNER_PEN / 2, -C.SPINNER_PEN / 2)
        p.setPen(QPen(T.TRACK, C.SPINNER_PEN))
        p.drawEllipse(rect)
        arc = QPen(T.ACCENT, C.SPINNER_PEN)
        arc.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(arc)
        turn = core.ticks(self._clock.elapsed()) % core.SPINNER_FRAMES / core.SPINNER_FRAMES
        p.drawArc(rect, round((90 - turn * 360) * 16), -90 * 16)


class EmptyState(QWidget):
    """Centered Muted sentence and one action hint with its key: `Nothing here yet.` / `Press [N] to add a task.`"""

    def __init__(self, message: str, hint: str = "", key: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setSpacing(S[2])
        lay.addStretch(1)
        msg = label(message, "muted")
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(msg)
        if hint:
            before, _, after = hint.partition(key) if key and key in hint else (hint, "", "")
            parts = [label(before.rstrip(), "faint")] + ([kbd(key), label(after.lstrip(), "faint")] if key and key in hint else [])
            line = row(*parts, spacing=S[1] + 2)
            line.insertStretch(0, 1)
            line.addStretch(1)
            lay.addLayout(line)
        lay.addStretch(1)


class TopBar(QFrame):
    """`◆ app` (brand) and the page title, over a Border line."""

    def __init__(self, app_name: str, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "topbar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(S[5], S[3], S[5], S[3])
        lay.setSpacing(S[4])
        lay.addWidget(label(f"◆ {app_name}", "brand"))
        if title:
            lay.addWidget(label(title, "title"))
        lay.addStretch(1)


class StatusBar(QFrame):
    """The page's key hints (from its keymap: `[key] hint`) and a status message at the right."""

    def __init__(self, keymap: Keymap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "statusbar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(S[4], S[1], S[4], S[1])
        lay.setSpacing(S[4])
        for key, hint in keymap.hints():
            lay.addLayout(row(kbd(key), label(hint), spacing=S[1] + 2))
        lay.addStretch(1)
        self._message = label("")
        lay.addWidget(self._message)

    def set_message(self, text: str, status: Status | None = None) -> None:
        self._message.setText(f"{status.icon} {text}" if status else text)
        self._message.setProperty("status", status.name.lower() if status else None)
        self._message.style().unpolish(self._message)
        self._message.style().polish(self._message)

    @property
    def message(self) -> str:
        return self._message.text()


def list_item(text: str) -> QListWidgetItem:
    return QListWidgetItem(text)
