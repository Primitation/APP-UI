"""Words the library's parts show on their own (buttons, titles, the help). English by default; an app in another
language sets them once at start: `quag.text.set(quag.text.FR)`. Same table as the Rust `text` and Solid `text.ts`."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QuagText:
    cancel: str
    close: str
    search_placeholder: str
    commands: str
    keys: str
    no_command: str
    app_group: str
    key_commands: str
    key_help: str
    key_back: str


EN = QuagText(cancel="Cancel", close="Close", search_placeholder="Search…", commands="Commands", keys="Keys",
              no_command="No command matches.", app_group="App", key_commands="commands", key_help="this help",
              key_back="close / back")
#: French, ready to use: `quag.text.set(quag.text.FR)`.
FR = QuagText(cancel="Annuler", close="Fermer", search_placeholder="Rechercher…", commands="Commandes", keys="Touches",
              no_command="Aucune commande ne correspond.", app_group="App", key_commands="commandes",
              key_help="cette aide", key_back="fermer / retour")

_current = EN


def set(t: QuagText) -> None:  # noqa: A001 (same name as the Rust `text::set`)
    """Replaces the library's words (call before building the first page)."""
    global _current
    _current = t


def qt() -> QuagText:
    """The library's words as set now."""
    return _current
