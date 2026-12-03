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
        await pilot.pause()
        assert isinstance(app.screen, HelpOverlay)
        await pilot.press("escape")
        await pilot.pause()
        assert isinstance(app.screen, Tasks)
    run(go)


def test_palette_filters_and_runs_the_same_action():
    async def go(app, pilot):
        app.screen.set_focus(None)
        await pilot.press("ctrl+k")
        await pilot.pause()
        assert isinstance(app.screen, CommandPalette)
        assert [b.command for b in app.screen._shown] == ["New task", "Edit task", "Delete task"], "danger last"
        await pilot.press("z", "z")
        assert app.screen._shown == [] and app.screen.query_one(".q-empty-line").display
        await pilot.press("backspace", "backspace", "e", "d", "i")
        assert [b.command for b in app.screen._shown] == ["Edit task"]
        await pilot.press("enter")
        await pilot.pause()
        assert page(app).log_ == ["edit"]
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
        await pilot.pause()
        assert isinstance(app.screen, ConfirmDialog)
        await pilot.press("escape")  # Esc keeps the task
        await pilot.pause()
        app.screen.query(QButton)[2].focus()
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("right", "enter")  # Cancel → Delete
        await pilot.pause()
        assert page(app).log_ == ["edit", "kept", "deleted"]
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
