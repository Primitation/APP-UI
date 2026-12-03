"""Pages: they place elements and say what each key does (ONE keymap per page: the status bar hints, `?` help
and Ctrl K commands read it, and a key runs its binding's `action_<id>`)."""
from __future__ import annotations

from textual.app import ComposeResult

from quag.core import Binding, Keymap, Status
from quag.keys import standard
from quag.tui import ConfirmDialog, QuagPage, toast

from . import consts as C
from .elements import Item, TaskList, sample


class Home(QuagPage):
    APP, TITLE_TEXT = C.APP_NAME, "Home"
    KEYMAP = Keymap([
        Binding("↑ ↓", "move", "Move", hint="move"),
        Binding("space", "mark done / reopen", "Act", hint="done", command="Mark done / reopen", action="done"),
        Binding("n", "new item", "Act", hint="new", command="New item", action="new"),
        Binding("del", "delete (asks first)", "Act", command="Delete item", action="delete", danger=True),
        Binding("q", "quit", "App", command="Quit", action="quit"),
        *standard(),
    ])

    def __init__(self) -> None:
        super().__init__()
        self.items = sample()

    def compose_page(self) -> ComposeResult:
        yield TaskList(self.items, id="tasks")

    @property
    def tasks(self) -> TaskList:
        return self.query_one(TaskList)

    async def action_done(self) -> None:
        i = self.tasks.selected
        if i is None:
            return
        self.items[i].done = not self.items[i].done
        await self.tasks.show(select=i)
        toast(self.app, "Marked done" if self.items[i].done else "Reopened")

    async def action_new(self) -> None:
        self.items.append(Item(C.NEW_ITEM))
        await self.tasks.show(select=len(self.items) - 1)

    def action_delete(self) -> None:
        i = self.tasks.selected
        if i is None:
            return

        async def done(ok: bool | None) -> None:
            if ok:
                title = self.items.pop(i).title
                await self.tasks.show(select=i)
                toast(self.app, f"Deleted “{title}”", Status.OK)

        self.app.push_screen(ConfirmDialog("Delete item?", f"“{self.items[i].title}” will be gone.", "Delete"), done)

    def action_quit(self) -> None:
        self.app.exit()
