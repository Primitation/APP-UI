"""The Textual parts, driven by Textual's test pilot: keys run their actions, the help and the palette read the
same keymap, buttons do what their key does, the confirm dialog asks first. Skipped without `quag[tui]`."""
from __future__ import annotations

import asyncio

import pytest

pytest.importorskip("textual")

from textual.app import ComposeResult  # noqa: E402

from quag.core import ActionButton, Binding, Keymap  # noqa: E402
from quag.tui import (BACK, COMMANDS, HELP, ButtonRow, CommandPalette, ConfirmDialog, EmptyState, HelpOverlay,  # noqa: E402
                      QButton, QuagApp, QuagPage, SmoothProgress, StatusBar, StepProgress)


class Tasks(QuagPage):
    APP, TITLE_TEXT = "pond", "tasks"
    KEYMAP = Keymap([
        Binding("n", "new task", "Act", hint="new", command="New task", action="new"),
        Binding("e", "edit", "Act", command="Edit task", action="edit"),
        Binding("d", "delete (asks first)", "Act", hint="delete", command="Delete task", action="delete", danger=True),
        COMMANDS, HELP, BACK,
    ])

    def __init__(self) -> None:
        super().__init__()
        self.log_: list[str] = []

    def compose_page(self) -> ComposeResult:
        yield EmptyState("Nothing here yet.", "Press N to add a task.", key="N")
        yield ButtonRow([ActionButton("Mark done", "new", "primary"), ActionButton("Edit", "edit"),
                         ActionButton("Delete", "delete", "danger")])
        yield SmoothProgress(0.6, id="smooth")
        yield StepProgress(5, done=2, current=0.5, id="steps")

    def action_new(self) -> None:
        self.log_.append("new")

    def action_edit(self) -> None:
        self.log_.append("edit")

    def action_delete(self) -> None:
        def done(ok: bool | None) -> None:
            self.log_.append("deleted" if ok else "kept")
        self.app.push_screen(ConfirmDialog("Delete task?", "“Write README” will be gone.", "Delete"), done)


class Pond(QuagApp):
    FIRST_PAGE = Tasks


def run(coro_fn):
    async def main():
        app = Pond()
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()
            await coro_fn(app, pilot)
    asyncio.run(main())


def page(app) -> Tasks:
    return next(s for s in app.screen_stack if isinstance(s, Tasks))


async def until(pilot, ready, what: str, timeout: float = 5.0) -> None:
    """Waits for Textual to get there (a screen opens after a few messages; slow machines need more than one pause)."""
    waited = 0.0
    while not ready():
        assert waited < timeout, f"timed out waiting for {what}"
        await pilot.pause(0.02)
        waited += 0.02


def dialog_ready(app) -> bool:
    return isinstance(app.screen, ConfirmDialog) and app.focused is not None and app.focused is app.screen.query(QButton).first()


def test_a_key_runs_its_binding():
    async def go(app, pilot):
        app.screen.set_focus(None)
        await pilot.press("n", "e")
        assert page(app).log_ == ["new", "edit"]
        hints = app.screen.query_one(StatusBar).render().plain
        assert "n new" in hints and "d delete" in hints and "ctrl+k commands" in hints and "? keys" in hints
    run(go)


def test_help_lists_the_keymap_and_closes():
    async def go(app, pilot):
        app.screen.set_focus(None)
        await pilot.press("question_mark")
        await until(pilot, lambda: isinstance(app.screen, HelpOverlay), "the help")
        await pilot.press("escape")
        await until(pilot, lambda: isinstance(app.screen, Tasks), "the page")
    run(go)


def test_palette_filters_and_runs_the_same_action():
    async def go(app, pilot):
        app.screen.set_focus(None)
        await pilot.press("ctrl+k")
        await until(pilot, lambda: isinstance(app.screen, CommandPalette) and hasattr(app.screen, "_shown"), "the palette")
        assert [b.command for b in app.screen._shown] == ["New task", "Edit task", "Delete task"], "danger last"
        await pilot.press("z", "z")
        assert app.screen._shown == [] and app.screen.query_one(".q-empty-line").display
        await pilot.press("backspace", "backspace", "e", "d", "i")
        assert [b.command for b in app.screen._shown] == ["Edit task"]
        await pilot.press("enter")
        await until(pilot, lambda: page(app).log_ == ["edit"], "the command to run")
    run(go)


def test_buttons_do_what_their_key_does_and_delete_asks_first():
    async def go(app, pilot):
        buttons = list(app.screen.query(QButton))
        buttons[0].focus()
        await pilot.pause()
        assert str(buttons[0].label).startswith("▸"), "focus is marked"
        await pilot.press("right")
        assert buttons[1].has_focus
        await pilot.press("enter")
        await pilot.press("right", "right")  # stops at the last
        assert buttons[2].has_focus
        await pilot.press("enter")
        await until(pilot, lambda: dialog_ready(app), "the confirm dialog, Cancel focused")
        await pilot.press("escape")  # Esc keeps the task
        await until(pilot, lambda: isinstance(app.screen, Tasks) and page(app).log_ == ["edit", "kept"], "Esc to keep it")
        app.screen.query(QButton)[2].focus()
        await pilot.press("enter")
        await until(pilot, lambda: dialog_ready(app), "the confirm dialog again")
        await pilot.press("right", "enter")  # Cancel → Delete
        await until(pilot, lambda: page(app).log_ == ["edit", "kept", "deleted"], "the delete to be confirmed")
    run(go)


def test_progress_draws_with_the_core_math():
    async def go(app, pilot):
        smooth = app.screen.query_one("#smooth", SmoothProgress)
        steps = app.screen.query_one("#steps", StepProgress)
        assert smooth.size.width == 100
        assert smooth.render().plain.rstrip() == "█" * 60
        s = steps.render().plain
        assert s.count(" ") == 4 and s.startswith("━" * 19 + " ") and "╸" not in s[:40]
    run(go)


def test_a_disabled_button_never_looks_pressable():
    """The disabled rule comes after every kind's own rule (same weight: the later one wins)."""
    from quag.tui import theme
    css = theme.css()
    for kind in ("primary", "danger", "ghost"):
        assert css.index(f"QButton.-{kind}:disabled") > css.index(f"QButton.-{kind} {{"), kind
    assert css.index("QButton:disabled") > css.index("QButton:hover")


def test_label_dot_takes_the_label_color():
    from quag.tui.widgets import label_dot
    assert label_dot(0).plain == "●" and str(label_dot(0).style).upper() == "#84D6F7"
    assert label_dot(None).plain == "○" and label_dot(99).plain == "○"


def test_a_list_selects_several_rows_and_a_menu_opens_at_the_item():
    from textual.widgets import ListItem, Static

    from quag.tui import ContextMenu, MenuItem, QSelectList

    async def go(app, pilot):
        rows = QSelectList(*(ListItem(Static(t)) for t in ("a.txt", "b.txt", "c.txt", "d.txt")))
        await app.screen.mount(rows)
        rows.focus()
        await pilot.pause()
        await pilot.click(rows.query(ListItem)[1])
        await pilot.click(rows.query(ListItem)[3], shift=True)
        assert rows.selection.items() == [1, 2, 3], "Shift-click: the range"
        await pilot.click(rows.query(ListItem)[2], control=True)
        assert rows.selection.items() == [1, 3], "Ctrl-click: out"
        await pilot.press("ctrl+a")
        assert rows.selection.items() == [0, 1, 2, 3]
        assert all(i.has_class("-picked") for i in rows.query(ListItem))
        got: list = []
        items = [MenuItem("Discard", "discard", "Del", danger=True), MenuItem("Ignore", "ignore")]
        app.push_screen(ContextMenu(items, at=(app.size.width - 2, app.size.height - 2)), got.append)
        await until(pilot, lambda: isinstance(app.screen, ContextMenu) and bool(app.screen.query(".q-menu")), "the menu")
        await pilot.pause()
        box = app.screen.query_one(".q-menu")
        assert box.region.right <= app.size.width and box.region.bottom <= app.size.height, "flipped inside the screen"
        await pilot.press("enter")  # Ignore first: danger items last
        await until(pilot, lambda: got == ["ignore"], "the menu's action")
    run(go)


def test_a_dialog_offers_choices():
    from quag.tui import ConfirmChoices

    async def go(app, pilot):
        got: list = []
        app.push_screen(ConfirmChoices("Switch branch", "You have changes on main.",
                                       ["Leave my changes on main", "Bring my changes to tides"], "Switch", choice=1), got.append)
        await until(pilot, lambda: isinstance(app.screen, ConfirmChoices), "the dialog")
        await pilot.press("enter")
        await until(pilot, lambda: got == [1], "the picked choice")
        app.push_screen(ConfirmChoices("Switch", "?", ["a", "b"], "Switch"), got.append)
        await until(pilot, lambda: isinstance(app.screen, ConfirmChoices), "the dialog again")
        await pilot.press("escape")
        await until(pilot, lambda: got == [1, None], "cancelled")
    run(go)
