"""This app's elements: library parts put to use. Pages only place them."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtWidgets import QStackedWidget, QWidget

from quag.qt import EmptyState, List
from quag.qt import theme as T


@dataclass
class Item:
    title: str
    meta: str = "today"
    done: bool = False


def sample() -> list[Item]:
    return [Item("First thing"), Item("Second thing"), Item("Third thing")]


class TaskList(QStackedWidget):
    """The items, or the empty state when there are none."""

    def __init__(self, items: list[Item], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.items = items
        self.list = List()
        self.addWidget(self.list)
        self.addWidget(EmptyState("Nothing here yet.", "Press n to add one.", key="n"))
        self.show_items()

    @property
    def selected(self) -> int | None:
        return self.list.currentRow() if self.items else None

    def show_items(self, select: int = 0) -> None:
        """Redraws the items (after a change) and selects `select`."""
        self.list.clear()
        for i in self.items:
            row = self.list.add(f"{i.title}    {i.meta}")
            if i.done:
                font = row.font()
                font.setStrikeOut(True)
                row.setFont(font)
                row.setForeground(T.color("FAINT"))
        self.setCurrentIndex(0 if self.items else 1)
        if self.items:
            self.list.setCurrentRow(max(0, min(select, len(self.items) - 1)))
