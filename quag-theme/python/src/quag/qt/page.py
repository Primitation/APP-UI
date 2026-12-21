"""Pages, overlays and the window for Qt: a page with ONE keymap (status bar hints, `?` help and Ctrl K commands
read it), the help, the command palette, the confirm dialog (also with choices), an item's menu and toasts. Overlays are drawn inside the window over
a dimmed backdrop (like the desktop CSS), not as separate OS windows."""
from __future__ import annotations

import sys
from typing import Callable, ClassVar, Sequence

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLineEdit,
                               QListWidgetItem, QMainWindow, QMenu, QRadioButton, QVBoxLayout, QWidget)

from .. import core
from ..core import ActionButton, Keymap, Status
from ..keys import BACK, COMMANDS, HELP
from ..text import qt
from . import consts as C, theme as T
from .keys import key_name
from .widgets import ButtonRow, List, StatusBar, TopBar, kbd, label, row

S = C.SPACE


class QuagPage(QWidget):
    """A page: TopBar, the page's content (`build`), StatusBar with the keymap's hints.

    Subclasses set `APP`, `TITLE_TEXT`, `KEYMAP`, add widgets in `build(body)` and write `action_<id>` methods: a
    key runs the action of its binding (`Keymap.find`), a command from the palette runs the same action, a
    `ButtonRow` button with that action too. Keys a focused part uses (a list's ↑ ↓, typing in a field) never
    reach the page.
    """

    APP: ClassVar[str] = "app"
    TITLE_TEXT: ClassVar[str] = ""
    KEYMAP: ClassVar[Keymap] = Keymap([COMMANDS, HELP, BACK])

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(TopBar(self.APP, self.TITLE_TEXT))
        self.body = QVBoxLayout()
        self.body.setContentsMargins(S[5], S[5], S[5], S[5])
        self.body.setSpacing(S[4])
        outer.addLayout(self.body, 1)
        self.status_bar = StatusBar(self.KEYMAP)
        outer.addWidget(self.status_bar)
        self.build(self.body)
        for r in self.findChildren(ButtonRow):
            r.pressed.connect(self.run_action)

    def build(self, body: QVBoxLayout) -> None:
        """Adds the page's content."""

    def first_focus(self) -> QWidget:
        """What has the keyboard when the page opens (its main list, say). Default: the page itself."""
        return self

    def status(self, message: str, status: Status | None = None) -> None:
        """Shows a message at the right of the status bar."""
        self.status_bar.set_message(message, status)

    def run_action(self, action: str) -> bool:
        fn = getattr(self, f"action_{action}", None)
        if fn is None:
            return False
        fn()
        return True

    def handle_key(self, e) -> bool:
        b = self.KEYMAP.find(key_name(e))
        return bool(b and b.action and self.run_action(b.action))

    def keyPressEvent(self, e) -> None:
        if self.handle_key(e):
            e.accept()
        else:
            super().keyPressEvent(e)

    def action_commands(self) -> None:
        CommandPalette(self.window(), self.KEYMAP, lambda a: a and self.run_action(a))

    def action_help(self) -> None:
        HelpOverlay(self.window(), self.KEYMAP)

    def action_back(self) -> None:
        """Esc on the page itself: nothing is open (overlays take their own Esc). Pages with a way back override it."""


class Overlay(QWidget):
    """Something open over the page: a dimmed backdrop over the whole window and a Raised card. It takes all
    keys while open (Tab stays inside), Esc closes it, and focus goes back where it was. `finished(result)`."""

    finished = Signal(object)
    #: where the card sits: center, or near the top (the command palette)
    AT_TOP: ClassVar[bool] = False
    WIDTH: ClassVar[int] = C.DIALOG_W
    #: what Esc and a click on the backdrop return
    CANCEL: ClassVar[object] = None

    def __init__(self, host: QWidget, on_done: Callable[[object], object] | None = None) -> None:
        super().__init__(host)
        self._back_to = QApplication.focusWidget()
        self.card = QFrame(self)
        self.card.setProperty("role", "popup")
        self.card.setFixedWidth(self.WIDTH)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(S[5], S[5], S[5], S[5])
        self.body.setSpacing(S[2])
        if on_done is not None:
            self.finished.connect(on_done)
        host.installEventFilter(self)
        self.build()
        self.setGeometry(host.rect())
        self.show()
        self.raise_()
        self._place()
        self.first_focus().setFocus(Qt.FocusReason.PopupFocusReason)

    def build(self) -> None:
        """Adds the card's content."""

    def first_focus(self) -> QWidget:
        return self

    def close_with(self, result: object) -> None:
        self.parentWidget().removeEventFilter(self)
        self.hide()
        if self._back_to is not None and self._back_to.isVisible():
            self._back_to.setFocus(Qt.FocusReason.PopupFocusReason)
        self.finished.emit(result)
        self.deleteLater()

    def _place(self) -> None:
        self.card.adjustSize()
        x = (self.width() - self.card.width()) // 2
        y = round(self.height() * C.PALETTE_TOP) if self.AT_TOP else (self.height() - self.card.height()) // 2
        self.card.move(max(0, x), max(0, y))

    def eventFilter(self, obj: QObject, e: QEvent) -> bool:
        if obj is self.parentWidget() and e.type() == QEvent.Type.Resize:
            self.setGeometry(obj.rect())
            self._place()
        return False

    def paintEvent(self, _e) -> None:
        QPainter(self).fillRect(self.rect(), T.BACKDROP)

    def mousePressEvent(self, e) -> None:
        if not self.card.geometry().contains(e.position().toPoint()):
            self.close_with(self.CANCEL)
        e.accept()

    def on_key(self, name: str) -> bool:
        """A key the card's parts didn't use. Return True if handled."""
        return False

    def keyPressEvent(self, e) -> None:
        name = key_name(e)
        if not self.on_key(name) and name == "esc":
            self.close_with(self.CANCEL)
        e.accept()  # modal: nothing reaches the page

    def focusNextPrevChild(self, forward: bool) -> bool:
        chain = [w for w in self.card.findChildren(QWidget)
                 if w.focusPolicy() & Qt.FocusPolicy.TabFocus and w.isVisible() and w.isEnabled()]
        if chain:
            cur = QApplication.focusWidget()
            i = chain.index(cur) if cur in chain else -1
            chain[(i + (1 if forward else -1)) % len(chain)].setFocus(Qt.FocusReason.TabFocusReason)
        return True


class HelpOverlay(Overlay):
    """Every key of the page, by group (`?`). Esc, `?` or q closes it."""

    WIDTH = C.PALETTE_W

    def __init__(self, host: QWidget, keymap: Keymap) -> None:
        self.keymap = keymap
        super().__init__(host)

    def build(self) -> None:
        self.body.addWidget(label(qt().keys, "dialog-title"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(S[3])
        grid.setVerticalSpacing(S[1] + 2)
        r = 0
        for gi, (group, bindings) in enumerate(self.keymap.groups()):
            head = label(group.upper(), "section")
            if gi:
                head.setContentsMargins(0, S[3], 0, 0)
            grid.addWidget(head, r, 0, 1, 2)
            r += 1
            for b in bindings:
                grid.addWidget(kbd(b.key), r, 0, Qt.AlignmentFlag.AlignLeft)
                grid.addWidget(label(b.what), r, 1)
                r += 1
        grid.setColumnStretch(1, 1)
        self.body.addSpacing(S[2])
        self.body.addLayout(grid)

    def on_key(self, name: str) -> bool:
        if name in ("?", "q"):
            self.close_with(None)
            return True
        return False


class CommandPalette(Overlay):
    """Ctrl K: the page's commands, filtered as you type (ignoring case), danger ones last and in Err. ↑ ↓ move,
    Enter runs the highlighted one (finishes with its action), Esc closes."""

    AT_TOP = True
    WIDTH = C.PALETTE_W

    def __init__(self, host: QWidget, keymap: Keymap, on_done: Callable[[object], object] | None = None) -> None:
        self.keymap = keymap
        super().__init__(host, on_done)

    def build(self) -> None:
        self.body.setContentsMargins(S[3], S[3], S[3], S[3])
        self.search = QLineEdit()
        self.search.setPlaceholderText(qt().search_placeholder)
        self.search.textChanged.connect(self._fill)
        self.list = List()
        self.list.setProperty("role", "palette")  # its rows are widgets with their own padding
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.itemClicked.connect(lambda item: self._run(self.list.row(item)))
        self.empty = label(qt().no_command, "faint")
        self.empty.setContentsMargins(S[3], S[3], S[3], S[3])
        self.body.addWidget(self.search)
        self.body.addWidget(self.list)
        self.body.addWidget(self.empty)
        self._fill("")

    def first_focus(self) -> QWidget:
        return self.search

    def _fill(self, query: str) -> None:
        self.shown = self.keymap.commands(query)
        self.list.clear()
        for b in self.shown:
            item = QListWidgetItem()
            line = QWidget()
            line.setLayout(row(label(b.command, status=Status.ERR if b.danger else None), kbd(b.key), stretch_at=1))
            line.layout().setContentsMargins(S[3], S[2], S[3], S[2])
            item.setSizeHint(QSize(0, line.sizeHint().height()))
            self.list.addItem(item)
            self.list.setItemWidget(item, line)
        self.list.setVisible(bool(self.shown))
        self.empty.setVisible(not self.shown)
        if self.shown:
            self.list.setCurrentRow(0)
            rows = min(len(self.shown), C.PALETTE_ROWS)
            self.list.setFixedHeight(sum(self.list.sizeHintForRow(i) for i in range(rows)) + 2)
        self._place()

    def _run(self, i: int) -> None:
        if 0 <= i < len(self.shown):
            self.close_with(self.shown[i].action)

    def on_key(self, name: str) -> bool:
        if name in ("↑", "↓") and self.shown:
            i = self.list.currentRow() + (1 if name == "↓" else -1)
            self.list.setCurrentRow(max(0, min(len(self.shown) - 1, i)))
            return True
        if name == "enter":
            self._run(self.list.currentRow())
            return True
        return False


class ConfirmDialog(Overlay):
    """Asks before something that can't be undone: title, what will happen, then Cancel (focused: the safe
    default) and the confirm button. ← → move, Enter presses, Esc cancels. Finishes with True only when the
    confirm button is pressed. Same as the Solid `ConfirmDialog`."""

    CANCEL = False

    def __init__(self, host: QWidget, title: str, message: str, confirm: str, on_done: Callable[[bool], object],
                 danger: bool = True, cancel: str = "") -> None:
        self.title_text, self.message, self.confirm, self.danger = title, message, confirm, danger
        self.cancel = cancel or qt().cancel
        super().__init__(host, on_done)

    def build(self) -> None:
        self.body.addWidget(label(self.title_text, "dialog-title"))
        msg = label(self.message, "muted")
        msg.setWordWrap(True)
        self.body.addWidget(msg)
        self.body.addSpacing(S[5] - S[2])
        self.buttons = ButtonRow([ActionButton(self.cancel, "cancel", "ghost"),
                                  ActionButton(self.confirm, "confirm", "danger" if self.danger else "primary")], end=True)
        self.buttons.pressed.connect(lambda a: self.close_with(a == "confirm"))
        self.body.addWidget(self.buttons)

    def first_focus(self) -> QWidget:
        return self.buttons.buttons[0]


class ConfirmChoices(Overlay):
    """A ConfirmDialog that offers choices under its message ("Leave my changes on main" / "Bring my changes to
    tides"): one is picked (↑ ↓), then Cancel or the confirm button. Finishes with the picked choice's index, or
    None when cancelled. Same as the Solid `ConfirmDialog` with `choices`."""

    def __init__(self, host: QWidget, title: str, message: str, choices: Sequence[str], confirm: str,
                 on_done: Callable[[int | None], object], choice: int = 0, danger: bool = False, cancel: str = "") -> None:
        self.title_text, self.message, self.choices, self.confirm, self.danger = title, message, list(choices), confirm, danger
        self.choice = max(0, min(len(self.choices) - 1, choice))
        self.cancel = cancel or qt().cancel
        super().__init__(host, on_done)

    def build(self) -> None:
        self.body.addWidget(label(self.title_text, "dialog-title"))
        msg = label(self.message, "muted")
        msg.setWordWrap(True)
        self.body.addWidget(msg)
        self.radios = [QRadioButton(c, self.card) for c in self.choices]
        group = QButtonGroup(self.card)
        for i, r in enumerate(self.radios):
            group.addButton(r, i)
            r.setChecked(i == self.choice)
            self.body.addWidget(r)
        group.idClicked.connect(lambda i: setattr(self, "choice", i))
        self.body.addSpacing(S[5] - S[2])
        self.buttons = ButtonRow([ActionButton(self.cancel, "cancel", "ghost"),
                                  ActionButton(self.confirm, "confirm", "danger" if self.danger else "primary")], end=True)
        self.buttons.pressed.connect(lambda a: self.close_with(self.choice if a == "confirm" else None))
        self.body.addWidget(self.buttons)

    def first_focus(self) -> QWidget:
        return self.radios[self.choice] if self.radios else self.buttons.buttons[0]


def context_menu(host: QWidget, items: Sequence[tuple[str, str, str, bool]], at: QPoint,
                 on_done: Callable[[str], object]) -> QMenu:
    """The menu of an item (right-click, or the Menu key on the focused one): `items` are (label, action, key,
    danger), danger ones last; opened at `at` (in `host`'s coordinates), right of and below it and flipped when it
    doesn't fit (`core.menu_place`, as every Quag stack). `on_done(action)` runs for the chosen item."""
    menu = QMenu(host)
    shown = sorted(items, key=lambda m: m[3])
    for i, (text, action, key, danger) in enumerate(shown):
        if danger and i > 0 and not shown[i - 1][3]:
            menu.addSeparator()  # danger items apart, as the Solid Menu draws them
        a = menu.addAction(f"{text}\t{key}" if key else text)
        a.setData(action)
    menu.triggered.connect(lambda a: on_done(a.data()))
    size = menu.sizeHint()
    win = host.window()
    p = host.mapTo(win, at)
    x, y = core.menu_place((p.x(), p.y()), (size.width(), size.height()), (win.width(), win.height()))
    menu.popup(win.mapToGlobal(QPoint(int(x), int(y))))
    return menu


def toast(host: QWidget, text: str, status: Status = Status.OK) -> QFrame:
    """`✓ Saved` for 3 s at the bottom right of the window: status icon + short text. Never takes a key or focus."""
    win = host.window()
    for old in win.findChildren(QFrame, "q-toast"):
        old.deleteLater()
    t = QFrame(win)
    t.setObjectName("q-toast")
    t.setProperty("role", "toast")
    t.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    t.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    lay = QHBoxLayout(t)
    lay.setContentsMargins(S[4], S[3], S[4], S[3])
    lay.setSpacing(S[3])
    lay.addWidget(label(status.icon, status=status))
    lay.addWidget(label(text))
    t.adjustSize()
    t.move(win.width() - t.width() - S[5], win.height() - t.height() - S[6])
    t.show()
    t.raise_()
    QTimer.singleShot(C.TOAST_MS, t.deleteLater)
    return t


class QuagWindow(QMainWindow):
    """The app window around one page. Keys nothing used go to the page's keymap."""

    def __init__(self, page: QuagPage, size: tuple[int, int] = (1100, 720)) -> None:
        super().__init__()
        self.page = page
        self.setWindowTitle(page.APP)
        self.setCentralWidget(page)
        self.resize(*size)
        page.first_focus().setFocus()

    def keyPressEvent(self, e) -> None:
        if self.page.handle_key(e):
            e.accept()
        else:
            super().keyPressEvent(e)


def application(argv: list[str] | None = None) -> QApplication:
    """The QApplication in the Quag look (made once)."""
    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    T.apply(app)
    return app


def run(page_cls: type[QuagPage], argv: list[str] | None = None) -> int:
    """Shows `page_cls` in a window and runs the app until it closes."""
    app = application(argv)
    win = QuagWindow(page_cls())
    win.show()
    return app.exec()
