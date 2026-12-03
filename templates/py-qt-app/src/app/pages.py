"""Pages: they place elements and say what each key does (ONE keymap per page: the status bar hints, `?` help
and Ctrl K commands read it, and a key runs its binding's `action_<id>`)."""
from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from quag.core import Binding, Keymap
from quag.keys import standard
from quag.qt import ConfirmDialog, QuagPage, toast

from . import consts as C
from .elements import Item, TaskList, sample


class Home(QuagPage):
    APP, TITLE_TEXT = C.APP_NAME, "Home"
    KEYMAP = Keymap([
        Binding("↑ ↓", "move", "Move", hint="move"),
        Binding("space", "mark done / reopen", "Act", hint="done", command="Mark done / reopen", action="done"),
        Binding("n", "new item", "Act", hint="new", command="New item", action="new"),
        Binding("del", "delete (asks first)", "Act", command="Delete item", action="delete", danger=True),
        Binding("ctrl+q", "quit", "App", command="Quit", action="quit"),
        *standard(),
    ])

    def build(self, body: QVBoxLayout) -> None:
        self.items = sample()
        self.tasks = TaskList(self.items)
        body.addWidget(self.tasks, 1)

    def first_focus(self) -> QWidget:
        return self.tasks.list

    def action_done(self) -> None:
        i = self.tasks.selected
        if i is None:
            return
        self.items[i].done = not self.items[i].done
        self.tasks.show_items(select=i)
        toast(self, "Marked done" if self.items[i].done else "Reopened")

    def action_new(self) -> None:
        self.items.append(Item(C.NEW_ITEM))
        self.tasks.show_items(select=len(self.items) - 1)

    def action_delete(self) -> None:
        i = self.tasks.selected
        if i is None:
            return

        def done(ok: bool) -> None:
            if ok:
                title = self.items.pop(i).title
                self.tasks.show_items(select=i)
                toast(self, f"Deleted “{title}”")

        ConfirmDialog(self.window(), "Delete item?", f"“{self.items[i].title}” will be gone.", "Delete", done)

    def action_quit(self) -> None:
        self.window().close()
