"""The Qt parts, offscreen: keys run their actions, the help and the palette read the same keymap, buttons do
what their key does, the confirm dialog asks first, colors come from the core palette. Skipped without `quag[qt]`."""
from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from quag import PALETTE  # noqa: E402
from quag.core import ActionButton, Binding, Keymap  # noqa: E402
from quag.keys import BACK, COMMANDS, HELP  # noqa: E402
from quag.qt import (ButtonRow, CommandPalette, ConfirmDialog, EmptyState, HelpOverlay, List, Progress,  # noqa: E402
                     QuagPage, QuagWindow, Spinner, StepProgress, Table, application, theme, toast)

K = Qt.Key


class Tasks(QuagPage):
    APP, TITLE_TEXT = "pond", "Tasks"
    KEYMAP = Keymap([
        Binding("n", "new task", "Act", hint="new", command="New task", action="new"),
        Binding("e", "edit", "Act", command="Edit task", action="edit"),
        Binding("del", "delete (asks first)", "Act", hint="delete", command="Delete task", action="delete", danger=True),
        COMMANDS, HELP, BACK,
    ])

    def build(self, body) -> None:
        self.log: list[str] = []
        self.list = List(["Write README", "Fix the build", "Ship v0.2.0"])
        body.addWidget(self.list, 1)
        self.table = Table(["Name", "Size"], [["core", "1.3 KiB"], ["tui", "412 MiB"]], numeric=[1])
        body.addWidget(self.table)
        body.addWidget(EmptyState("Nothing here yet.", "Press N to add a task.", key="N"))
        self.progress = Progress(0.6)
        body.addWidget(self.progress)
        self.steps = StepProgress(5, done=2, current=0.5)
        body.addWidget(self.steps)
        body.addWidget(Spinner("Loading…"))
        self.row = ButtonRow([ActionButton("Mark done", "new", "primary"), ActionButton("Edit", "edit"),
                              ActionButton("Delete", "delete", "danger")])
        body.addWidget(self.row)

    def action_new(self) -> None:
        self.log.append("new")

    def action_edit(self) -> None:
        self.log.append("edit")

    def action_delete(self) -> None:
        self.dialog = ConfirmDialog(self.window(), "Delete task?", "“Write README” will be gone.", "Delete",
                                    lambda ok: self.log.append("deleted" if ok else "kept"))


@pytest.fixture()
def win():
    application([])
    w = QuagWindow(Tasks(), size=(900, 640))
    w.show()
    QTest.qWaitForWindowExposed(w)
    w.activateWindow()
    w.page.setFocus()
    yield w
    w.close()
    w.deleteLater()
    QApplication.processEvents()


def press(key, mods=Qt.KeyboardModifier.NoModifier, text: str = "") -> None:
    target = QApplication.focusWidget()
    assert target is not None, "something has focus"
    QTest.keyClick(target, key, mods)
    QApplication.processEvents()


def overlay(w, cls):
    found = [o for o in w.findChildren(cls) if o.isVisible()]
    return found[0] if found else None


def test_a_key_runs_its_binding_and_parts_keep_their_keys(win):
    press(K.Key_N)
    press(K.Key_E)
    assert win.page.log == ["new", "edit"]
    win.page.list.setFocus()
    press(K.Key_Down)  # the list uses ↓ itself
    assert win.page.list.currentRow() == 1
    press(K.Key_N)  # a list doesn't use n: the page does
    assert win.page.log == ["new", "edit", "new"]
    hints = [w.text() for w in win.page.status_bar.findChildren(QLabel)]
    assert {"n", "new", "del", "delete", "ctrl+k", "commands", "?", "keys"} <= set(hints)


def test_help_lists_the_keymap_and_closes(win):
    press(K.Key_Question, text="?")
    help_ = overlay(win, HelpOverlay)
    assert help_ is not None
    texts = [w.text() for w in help_.findChildren(QLabel)]
    assert "ACT" in texts and "APP" in texts and "delete (asks first)" in texts and "ctrl+k" in texts
    press(K.Key_Escape)
    assert overlay(win, HelpOverlay) is None and QApplication.focusWidget() is win.page


def test_palette_filters_and_runs_the_same_action(win):
    press(K.Key_K, Qt.KeyboardModifier.ControlModifier)
    pal = overlay(win, CommandPalette)
    assert pal is not None and QApplication.focusWidget() is pal.search
    assert [b.command for b in pal.shown] == ["New task", "Edit task", "Delete task"], "danger last"
    QTest.keyClicks(pal.search, "zz")
    assert pal.shown == [] and pal.empty.isVisibleTo(pal) and not pal.list.isVisibleTo(pal)
    pal.search.clear()
    QTest.keyClicks(pal.search, "EDI")
    assert [b.command for b in pal.shown] == ["Edit task"]
    press(K.Key_Return)
    assert overlay(win, CommandPalette) is None and win.page.log == ["edit"]
    press(K.Key_K, Qt.KeyboardModifier.ControlModifier)
    press(K.Key_Down)
    press(K.Key_Down)
    press(K.Key_Return)  # ↓ ↓ Enter: the third command, Delete, asks first
    dlg = overlay(win, ConfirmDialog)
    assert dlg is not None and QApplication.focusWidget() is dlg.buttons.buttons[0], "Cancel is focused"
    press(K.Key_Escape)
    assert win.page.log == ["edit", "kept"]


def test_buttons_do_what_their_key_does_and_delete_asks_first(win):
    b = win.page.row.buttons
    b[0].setFocus()
    press(K.Key_Right)
    assert b[1].hasFocus()
    press(K.Key_Return)
    press(K.Key_Right)
    press(K.Key_Right)  # stops at the last
    assert b[2].hasFocus()
    press(K.Key_Space)
    dlg = overlay(win, ConfirmDialog)
    press(K.Key_Tab)  # Tab stays inside the dialog
    assert QApplication.focusWidget() in dlg.buttons.buttons
    dlg.buttons.buttons[0].setFocus()
    press(K.Key_Right)
    press(K.Key_Return)  # Cancel → Delete
    assert win.page.log == ["edit", "deleted"]
    assert QApplication.focusWidget() is b[2], "focus goes back"
    press(K.Key_Delete)
    overlay(win, ConfirmDialog).buttons.buttons[0].click()
    assert win.page.log == ["edit", "deleted", "kept"]


def test_progress_toast_and_spinner(win):
    assert win.page.progress.fraction == pytest.approx(0.6)
    win.page.progress.set_fraction(0.25)
    QTest.qWait(200)
    assert win.page.progress.fraction == pytest.approx(0.25), "glides one tick, then is there"
    assert win.page.steps.fills() == [1.0, 1.0, 0.5, 0.0, 0.0]
    t = toast(win.page, "Saved")
    assert t.isVisible() and t.focusPolicy() == Qt.FocusPolicy.NoFocus
    assert win.findChildren(Spinner)[0].tick() >= 0


def test_the_stylesheet_uses_only_palette_colors():
    css = theme.stylesheet()
    hexes = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}\b", css)}
    allowed = set(PALETTE.values()) | {theme._over("BORDER", "QUAG", 0x1F), theme._over("BORDER", "ERR", 0x22),
                                       theme._over("BG", "QUAG", 0x1F)}
    assert hexes <= allowed, hexes - allowed
    sources = Path(theme.__file__).parent
    for f in sources.glob("*.py"):
        if f.name != "theme.py":
            assert not re.search(r"#[0-9A-Fa-f]{6}\b", f.read_text()), f"{f.name}: colors live in theme.py"


def test_a_disabled_button_never_looks_pressable():
    """The disabled rule comes after every kind's own rule (same weight: the later one wins)."""
    css = theme.stylesheet()
    for kind in ("primary", "danger", "ghost"):
        assert css.index(f'QPushButton[kind="{kind}"]:disabled') > css.index(f'QPushButton[kind="{kind}"] {{'), kind
    assert css.index("QPushButton:disabled") > css.index("QPushButton:hover")


def test_label_dot_takes_the_label_color():
    application([])
    from quag.qt.widgets import label_dot
    w = label_dot(5)
    assert w.text() == "●" and w.palette().color(w.foregroundRole()).name().upper() == "#F28DB2"
    assert label_dot(None).text() == "○"


def test_a_list_takes_several_rows_a_dialog_offers_choices_and_a_menu_opens_at_a_point(win):
    from PySide6.QtCore import QPoint

    from quag.qt import ConfirmChoices, context_menu
    multi = List(["a.txt", "b.txt", "c.txt"], multi=True)
    multi.item(0).setSelected(True)
    multi.item(2).setSelected(True)
    assert multi.picked() == [0, 2]
    got: list = []
    d = ConfirmChoices(win, "Switch branch", "You have changes on main.",
                       ["Leave my changes on main", "Bring my changes to tides"], "Switch", got.append, choice=1)
    assert d.radios[1].isChecked() and d.radios[1].hasFocus()
    d.radios[0].click()
    d.buttons.buttons[1].click()
    assert got == [0]
    menu = context_menu(win, [("Discard", "discard", "Del", True), ("Ignore", "ignore", "", False)],
                        QPoint(win.width() - 4, win.height() - 4), got.append)
    QApplication.processEvents()
    labels = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert labels == ["Ignore", "Discard\tDel"], "danger last"
    g = menu.geometry()
    top_left = win.mapToGlobal(QPoint(0, 0))
    assert g.right() <= top_left.x() + win.width() and g.bottom() <= top_left.y() + win.height(), "inside the window"
    menu.actions()[0].trigger()
    assert got == [0, "ignore"]
    menu.close()
