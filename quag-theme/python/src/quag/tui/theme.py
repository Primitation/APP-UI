"""The Quag look for Textual (DESIGN.md §3 roles). The only place the Textual parts set colors: every value
comes from the core palette (`quag.core.PALETTE`), never a hand-written hex."""
from __future__ import annotations

from textual.theme import Theme

from ..core import PALETTE as P

#: Textual's own theme (scrollbars, built-in widgets) in Quag colors.
THEME = Theme(
    name="quag",
    primary=P["QUAG"],
    secondary=P["BODY"],
    accent=P["GILL"],
    warning=P["WARN"],
    error=P["ERR"],
    success=P["OK"],
    foreground=P["TEXT"],
    background=P["BG"],
    surface=P["SURFACE"],
    panel=P["RAISED"],
    dark=True,
)


def css() -> str:
    """The stylesheet of the Quag parts (one place, one role per rule)."""
    return f"""
Screen {{ background: {P['BG']}; color: {P['TEXT']}; }}

/* panels: focused = Quag border + bold Quag title; else Border + Muted title */
.q-panel {{ border: round {P['BORDER']}; border-title-color: {P['MUTED']}; padding: 0 1; background: {P['BG']}; }}
.q-panel:focus-within {{ border: round {P['QUAG']}; border-title-color: {P['QUAG']}; border-title-style: bold; }}

/* header: ◆ app (Quag bold) + screen (Muted); footer: key hints + status */
AppHeader {{ height: 2; padding: 0 1; color: {P['MUTED']}; }}
StatusBar {{ dock: bottom; height: 1; padding: 0 1; color: {P['MUTED']}; }}

/* buttons: one row high. Primary = BG on Quag (max one per screen); others Text on Border; danger Err bold */
QButton {{ min-width: 0; width: auto; height: 1; border: none; padding: 0; margin: 0 2 0 0;
           background: {P['BORDER']}; color: {P['TEXT']}; text-style: none; }}
QButton:hover {{ background: {P['RAISED']}; }}
QButton.-primary {{ background: {P['QUAG']}; color: {P['BG']}; }}
QButton.-primary:hover {{ background: {P['QUAG_HI']}; }}
QButton.-danger {{ color: {P['ERR']}; text-style: bold; }}
QButton.-ghost {{ background: {P['BG']}; color: {P['MUTED']}; }}
QButton:focus {{ text-style: bold underline; }}
QButton.-primary:focus {{ background: {P['QUAG_HI']}; }}
QButton.-secondary:focus, QButton.-ghost:focus {{ color: {P['QUAG_HI']}; }}
/* disabled, whatever the kind: last so it wins (a disabled primary must not look pressable) */
QButton:disabled, QButton.-primary:disabled, QButton.-danger:disabled, QButton.-ghost:disabled {{
    background: {P['SURFACE']}; color: {P['FAINT']}; text-style: none; }}
ButtonRow {{ height: 1; width: auto; }}

/* lists and tables: the selected row of a focused list is Quag Hi bold on Raised, with a ▌ marker */
QList {{ background: {P['BG']}; border: none; }}
QList > ListItem {{ background: {P['BG']}; color: {P['TEXT']}; padding: 0 0 0 1; }}
QList > ListItem.-highlight {{ background: {P['SURFACE']}; }}
QList:focus > ListItem.-highlight {{ background: {P['RAISED']}; color: {P['QUAG_HI']}; text-style: bold;
                                     border-left: outer {P['QUAG']}; padding: 0; }}
QSelectList > ListItem.-picked {{ background: {P['SURFACE']}; color: {P['QUAG_HI']}; }}
QSelectList:focus > ListItem.-picked {{ background: {P['RAISED']}; color: {P['QUAG_HI']}; text-style: bold; }}
.q-popup RadioSet {{ background: {P['RAISED']}; border: none; margin: 0 0 1 0; }}
QTable {{ background: {P['BG']}; }}
QTable > .datatable--header {{ background: {P['BG']}; color: {P['MUTED']}; text-style: bold; }}
QTable > .datatable--cursor {{ background: {P['SURFACE']}; color: {P['TEXT']}; }}
QTable:focus > .datatable--cursor {{ background: {P['RAISED']}; color: {P['QUAG_HI']}; text-style: bold; }}
QTable > .datatable--even-row, QTable > .datatable--odd-row {{ background: {P['BG']}; }}

/* progress: Quag fill on a Surface track; numbers beside it, never on it */
SmoothProgress, StepProgress {{ height: 1; }}
Spinner {{ height: 1; width: auto; color: {P['MUTED']}; }}

/* empty state: centered Muted sentence + one Quag action hint */
EmptyState {{ width: 1fr; height: 1fr; align: center middle; content-align: center middle; color: {P['MUTED']}; }}

/* popups: Raised, Quag border, roomy padding */
.q-popup {{ background: {P['RAISED']}; border: round {P['QUAG']}; border-title-color: {P['QUAG']};
            border-title-style: bold; padding: 1 2; width: auto; height: auto; max-width: 72; }}
ModalScreen {{ align: center middle; background: {P['BG']} 60%; }}
/* an item's menu: where it was opened (core.menu_place), over the page as it is */
ContextMenu {{ align: left top; background: transparent; }}
.q-popup.q-menu {{ padding: 0; max-width: 100%; }}
.q-popup Input {{ background: {P['BG']}; border: none; color: {P['TEXT']}; padding: 0 1; height: 1; margin: 0 0 1 0; }}
.q-popup OptionList {{ background: {P['RAISED']}; border: none; height: auto; max-height: 16; padding: 0; }}
.q-popup OptionList > .option-list--option-highlighted {{ background: {P['BG']}; color: {P['QUAG_HI']}; text-style: bold; }}
.q-popup .q-question {{ margin: 0 0 1 0; width: auto; color: {P['MUTED']}; }}
.q-popup .q-empty-line {{ color: {P['FAINT']}; padding: 0 1; }}

/* toasts: status icon + short text, Raised */
Toast {{ background: {P['RAISED']}; color: {P['TEXT']}; border-left: none; padding: 0 1; }}
Toast.-information {{ color: {P['OK']}; }}
Toast.-warning {{ color: {P['WARN']}; }}
Toast.-error {{ color: {P['ERR']}; }}
"""


#: Styles for text inside parts (Rich markup colors), from the same palette.
KEY = f"bold {P['GILL']}"
LABEL = P["MUTED"]
FAINT = P["FAINT"]
TITLE = f"bold {P['QUAG']}"
HEADING = f"bold {P['BODY']}"
ACCENT = P["QUAG"]
TRACK = P["BORDER"]
SURFACE = P["SURFACE"]
STATUS = {"OK": P["OK"], "WARN": P["WARN"], "ERR": P["ERR"], "INFO": P["BODY"]}
