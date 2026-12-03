"""Pages and overlays for Textual: a page with ONE keymap (hints, `?` help and Ctrl K commands read it), the
help, the command palette, the confirm dialog, and toasts."""
from __future__ import annotations

from typing import ClassVar

from rich.text import Text
from textual import events
from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from .. import core
from ..core import Keymap, Status
from ..keys import BACK, COMMANDS, HELP
from ..text import qt
from . import theme as T
from .keys import key_name
from .widgets import AppHeader, ButtonRow, StatusBar

__all__ = ["BACK", "COMMANDS", "HELP", "QuagPage", "QuagApp", "HelpOverlay", "CommandPalette", "ConfirmDialog", "toast"]


class QuagPage(Screen):
    """A page: AppHeader on top, the page's widgets, StatusBar at the bottom with the keymap's hints.

    Subclasses set `APP`, `TITLE_TEXT`, `KEYMAP` and write `action_<id>` methods: a key runs the action of its
    binding (`Keymap.find`), a command from the palette runs the same action, a button with that action too.
    """

    APP: ClassVar[str] = "app"
    TITLE_TEXT: ClassVar[str] = ""
    KEYMAP: ClassVar[Keymap] = Keymap([COMMANDS, HELP, BACK])

    def compose_page(self) -> ComposeResult:
        """The page's content (between the header and the status bar)."""
        yield from ()

    def compose(self) -> ComposeResult:
        yield AppHeader(self.APP, self.TITLE_TEXT)
        yield from self.compose_page()
        yield StatusBar(self.KEYMAP)

    def status(self, message: str) -> None:
        """Shows a message at the right of the status bar."""
        self.query_one(StatusBar).message = message

    async def on_key(self, event: events.Key) -> None:
        b = self.KEYMAP.find(key_name(event))
        if b is not None and b.action:
            event.stop()
            await self.run_action(b.action)

    async def on_button_row_pressed(self, message: ButtonRow.Pressed) -> None:
        await self.run_action(message.action)

    def action_commands(self) -> None:
        self.app.push_screen(CommandPalette(self.KEYMAP), self._run_command)

    def action_help(self) -> None:
        self.app.push_screen(HelpOverlay(self.KEYMAP))

    def action_back(self) -> None:
        if len(self.app.screen_stack) > 2:
            self.app.pop_screen()

    async def _run_command(self, action: str | None) -> None:
        if action:
            await self.run_action(action)


class HelpOverlay(ModalScreen[None]):
    """Every key of the page, by group. Esc, `?` or q closes it."""

    def __init__(self, keymap: Keymap) -> None:
        super().__init__()
        self.keymap = keymap

    def compose(self) -> ComposeResult:
        kw = max((core.width(b.key) for b in self.keymap), default=0) + 2
        t = Text()
        for gi, (group, bindings) in enumerate(self.keymap.groups()):
            if gi:
                t.append("\n")
            t.append(f"{group}\n", T.HEADING)
            for b in bindings:
                t.append(b.key + " " * (kw - core.width(b.key)), T.KEY)
                t.append(f"{b.what}\n", T.LABEL)
        box = Static(t.rstrip() or t, classes="q-popup")
        box.border_title = qt().keys
        yield box

    def on_key(self, event: events.Key) -> None:
        if key_name(event) in ("esc", "?", "q"):
            event.stop()
            self.dismiss(None)


class CommandPalette(ModalScreen["str | None"]):
    """Ctrl K: the page's commands, filtered as you type (ignoring case), danger ones last and in Err.
    Enter runs the highlighted one (dismisses with its action), Esc closes."""

    def __init__(self, keymap: Keymap) -> None:
        super().__init__()
        self.keymap = keymap

    def compose(self) -> ComposeResult:
        with Vertical(classes="q-popup") as box:
            box.border_title = qt().commands
            yield Input(placeholder=qt().search_placeholder)
            yield OptionList()
            yield Static(qt().no_command, classes="q-empty-line")

    def on_mount(self) -> None:
        self._fill("")
        self.query_one(Input).focus()

    def _fill(self, query: str) -> None:
        ol = self.query_one(OptionList)
        ol.clear_options()
        self._shown = self.keymap.commands(query)
        for b in self._shown:
            label = Text.assemble((b.command, T.STATUS["ERR"] if b.danger else ""), ("  ", ""), (b.key, T.FAINT))
            ol.add_option(Option(label))
        if self._shown:
            ol.highlighted = 0
        ol.display = bool(self._shown)
        self.query_one(".q-empty-line").display = not self._shown

    def on_input_changed(self, event: Input.Changed) -> None:
        self._fill(event.value)

    def on_key(self, event: events.Key) -> None:
        name = key_name(event)
        ol = self.query_one(OptionList)
        if name == "esc":
            event.stop()
            self.dismiss(None)
        elif name in ("↑", "↓") and self._shown:
            event.stop()
            i = (ol.highlighted or 0) + (1 if name == "↓" else -1)
            ol.highlighted = max(0, min(len(self._shown) - 1, i))
        elif name == "enter":
            event.stop()
            i = ol.highlighted
            self.dismiss(self._shown[i].action if self._shown and i is not None else None)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(self._shown[event.option_index].action)


class ConfirmDialog(ModalScreen[bool]):
    """Asks before something that can't be undone: title, what will happen, then Cancel (focused: the safe
    default) and the confirm button. ← → move, Enter presses, Esc cancels. Dismisses with True only when the
    confirm button is pressed. Same as the Solid `ConfirmDialog`."""

    def __init__(self, title: str, message: str, confirm: str, danger: bool = True, cancel: str = "") -> None:
        super().__init__()
        self.title_text, self.message, self.confirm, self.danger = title, message, confirm, danger
        self.cancel = cancel or qt().cancel

    def compose(self) -> ComposeResult:
        with Vertical(classes="q-popup") as box:
            box.border_title = self.title_text
            yield Static(self.message, classes="q-question")
            yield ButtonRow([core.ActionButton(self.cancel, "cancel", "ghost"),
                             core.ActionButton(self.confirm, "confirm", "danger" if self.danger else "primary")])

    def on_mount(self) -> None:
        self.query("QButton").first().focus()

    def on_button_row_pressed(self, message: ButtonRow.Pressed) -> None:
        message.stop()
        self.dismiss(message.action == "confirm")

    def on_key(self, event: events.Key) -> None:
        if key_name(event) == "esc":
            event.stop()
            self.dismiss(False)


def toast(app: App, text: str, status: Status = Status.OK) -> None:
    """`✓ Saved` for 3 s: status icon + short text."""
    severity = {Status.OK: "information", Status.INFO: "information", Status.WARN: "warning", Status.ERR: "error"}[status]
    app.notify(f"{status.icon} {text}", severity=severity, timeout=3)


class QuagApp(App):
    """An app in the Quag look: its theme and stylesheet, and the first page (`FIRST_PAGE`)."""

    FIRST_PAGE: ClassVar[type[QuagPage] | None] = None

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.register_theme(T.THEME)
        self.theme = T.THEME.name
        self.stylesheet.add_source(T.css(), read_from=("quag", "theme"), is_default_css=False)

    def on_mount(self) -> None:
        if self.FIRST_PAGE is not None:
            self.push_screen(self.FIRST_PAGE())
