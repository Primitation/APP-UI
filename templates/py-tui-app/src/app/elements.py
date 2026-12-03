"""This app's elements: library parts put to use. Pages only place them."""
from __future__ import annotations

from dataclasses import dataclass

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Label, ListItem

from quag.tui import EmptyState, QList
from quag.tui import theme as T


@dataclass
class Item:
    title: str
    meta: str = "today"
    done: bool = False


def sample() -> list[Item]:
    return [Item("First thing"), Item("Second thing"), Item("Third thing")]


def _row(item: Item) -> ListItem:
    title = Text(item.title, style=f"strike {T.FAINT}" if item.done else "")
    return ListItem(Label(Text.assemble(title, ("  ", ""), (item.meta, T.LABEL))))


class TaskList(Vertical):
    """The items, or the empty state when there are none."""

    DEFAULT_CSS = "TaskList { height: 1fr; } TaskList > QList { height: 1fr; }"

    def __init__(self, items: list[Item], **kw) -> None:
        super().__init__(**kw)
        self.items = items

    def compose(self) -> ComposeResult:
        yield QList(*[_row(i) for i in self.items])
        yield EmptyState("Nothing here yet.", "Press n to add one.", key="n")

    def on_mount(self) -> None:
        self._show_empty()

    def _show_empty(self) -> None:
        self.query_one(QList).display = bool(self.items)
        self.query_one(EmptyState).display = not self.items

    @property
    def selected(self) -> int | None:
        return self.query_one(QList).index if self.items else None

    async def show(self, select: int = 0) -> None:
        """Redraws the items (after a change) and selects `select`."""
        lv = self.query_one(QList)
        await lv.clear()
        await lv.extend([_row(i) for i in self.items])
        self._show_empty()
        if self.items:
            lv.index = max(0, min(select, len(self.items) - 1))
            lv.focus()
