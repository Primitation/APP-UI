"""The Quag look for Qt (DESIGN.md §8). The ONLY place the Qt parts set colors: every value comes from the core
palette (`quag.core.PALETTE`) or a tint of it, never a hand-written hex. Parts pick a look with a `role`
property (`QLabel[role="kbd"]`), never with their own colors."""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

from ..core import PALETTE as P
from . import consts as C


def color(name: str, alpha: int = 255) -> QColor:
    c = QColor(P[name])
    c.setAlpha(alpha)
    return c


def label_color(i: int | None) -> QColor:
    """Label color `i` (blue … sand, from the core); no label: Faint."""
    from ..core import label_hex
    hex_ = label_hex(i) if i is not None else ""
    return QColor(hex_) if hex_ else color("FAINT")


def _rgba(name: str, alpha: int) -> str:
    c = QColor(P[name])
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


def _over(base: str, top: str, alpha: int) -> str:
    """`top` at `alpha` laid over `base`, as an opaque #hex (Qt draws some backgrounds without blending)."""
    b, t, a = QColor(P[base]), QColor(P[top]), alpha / 255
    mix = [round(x + (y - x) * a) for x, y in ((b.red(), t.red()), (b.green(), t.green()), (b.blue(), t.blue()))]
    return "#{:02X}{:02X}{:02X}".format(*mix)


#: Painted parts (spinner, step progress, backdrop) read these.
ACCENT = color("QUAG")
TRACK = color("RAISED")
FAILED = color("ERR")
BACKDROP = color("BG", round(C.BACKDROP_ALPHA * 255))


def font(mono: bool = False, px: int = C.TEXT_PX) -> QFont:
    f = QFont()
    f.setFamilies(list(C.MONO if mono else C.FONT))
    f.setPixelSize(px)
    return f


def palette() -> QPalette:
    """Qt's own roles in Quag colors (what QSS can't reach: placeholders, selection, links)."""
    pal = QPalette()
    roles = {
        QPalette.Window: "BG", QPalette.WindowText: "TEXT", QPalette.Base: "BG", QPalette.AlternateBase: "SURFACE",
        QPalette.Text: "TEXT", QPalette.Button: "BORDER", QPalette.ButtonText: "TEXT", QPalette.ToolTipBase: "RAISED",
        QPalette.ToolTipText: "TEXT", QPalette.PlaceholderText: "FAINT", QPalette.Highlight: "RAISED",
        QPalette.HighlightedText: "QUAG_HI", QPalette.Link: "QUAG", QPalette.BrightText: "ERR",
    }
    for role, name in roles.items():
        pal.setColor(role, color(name))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, color("FAINT"))
    return pal


def stylesheet() -> str:
    """The stylesheet of the Quag parts (one place, one role per rule)."""
    s, r = C.SPACE, C
    return f"""
QMainWindow, QDialog, QuagPage {{ background: {P['BG']}; color: {P['TEXT']}; }}
QToolTip {{ background: {P['RAISED']}; color: {P['TEXT']}; border: 1px solid {P['BORDER']}; padding: {s[1]}px {s[2]}px; }}

/* frame: top bar (brand + page title), status bar (hints + message) */
QFrame[role="topbar"] {{ border: none; border-bottom: 1px solid {P['BORDER']}; }}
QFrame[role="statusbar"] {{ background: {P['SURFACE']}; border: none; border-top: 1px solid {P['BORDER']}; }}
QFrame[role="statusbar"] QLabel {{ font-size: {r.SMALL_PX}px; color: {P['MUTED']}; }}
QLabel[role="brand"] {{ color: {P['QUAG']}; font-weight: 700; }}
QLabel[role="title"] {{ font-size: {r.PAGE_TITLE_PX}px; font-weight: 600; color: {P['TEXT']}; }}
QLabel[role="dialog-title"] {{ font-size: {r.DIALOG_TITLE_PX}px; font-weight: 600; color: {P['TEXT']}; }}
QLabel[role="section"] {{ font-size: {r.SMALL_PX}px; font-weight: 600; color: {P['BODY']}; }}
QLabel[role="muted"] {{ color: {P['MUTED']}; }}
QLabel[role="faint"] {{ color: {P['FAINT']}; }}
QLabel[role="kbd"], QFrame[role="statusbar"] QLabel[role="kbd"] {{
    padding: 1px {s[1] + 2}px; border-radius: {r.RADIUS_SM}px; background: {P['RAISED']}; color: {P['GILL']};
    border: 1px solid {P['BORDER']}; border-bottom-width: 2px; font-weight: 600; font-size: {r.KBD_PX}px; }}
QLabel[status="ok"] {{ color: {P['OK']}; }}
QLabel[status="warn"] {{ color: {P['WARN']}; }}
QLabel[status="err"] {{ color: {P['ERR']}; }}
QLabel[status="info"] {{ color: {P['BODY']}; }}

/* an item's menu: Raised, the hovered item Quag Hi on the background; danger items come last, after a line */
QMenu {{ background: {P['RAISED']}; border: 1px solid {P['BORDER']}; border-radius: {r.RADIUS}px; padding: {s[1]}px; }}
QMenu::item {{ padding: {s[1]}px {s[3]}px; color: {P['TEXT']}; border-radius: {r.RADIUS_SM}px; }}
QMenu::item:selected {{ background: {P['BG']}; color: {P['QUAG_HI']}; }}
QMenu::separator {{ height: 1px; background: {P['BORDER']}; margin: {s[1]}px 0; }}

/* buttons: 32 px, 6 px corners. Primary = BG on Quag (max one per screen); danger = Err text; ghost = no fill */
QPushButton {{ min-height: {r.BUTTON_H - 2 * r.FOCUS_RING}px; max-height: {r.BUTTON_H - 2 * r.FOCUS_RING}px;
    padding: 0 {s[4] - r.FOCUS_RING}px; border-radius: {r.RADIUS}px; border: {r.FOCUS_RING}px solid transparent;
    background: {P['BORDER']}; color: {P['TEXT']}; font-weight: 500; }}
QPushButton:hover {{ background: {_over('BORDER', 'QUAG', r.SOFT_ALPHA)}; }}
QPushButton:focus {{ border-color: {P['QUAG']}; }}
QPushButton[kind="primary"] {{ background: {P['QUAG']}; color: {P['BG']}; font-weight: 650; }}
QPushButton[kind="primary"]:hover {{ background: {P['QUAG_HI']}; }}
QPushButton[kind="primary"]:focus {{ border-color: {P['QUAG_HI']}; }}
QPushButton[kind="danger"] {{ color: {P['ERR']}; font-weight: 600; }}
QPushButton[kind="danger"]:hover {{ background: {_over('BORDER', 'ERR', r.DANGER_HOVER_ALPHA)}; }}
QPushButton[kind="ghost"] {{ background: transparent; color: {P['MUTED']}; }}
QPushButton[kind="ghost"]:hover {{ background: {P['RAISED']}; color: {P['TEXT']}; }}
/* disabled, whatever the kind: after the kinds so it wins (a disabled primary must not look pressable) */
QPushButton:disabled, QPushButton[kind="primary"]:disabled, QPushButton[kind="danger"]:disabled,
QPushButton[kind="ghost"]:disabled {{ background: {P['SURFACE']}; color: {P['FAINT']}; }}

/* inputs: BG, Border; focused = Quag border */
QLineEdit {{ min-height: {r.INPUT_H - 2}px; padding: 0 {s[3]}px; background: {P['BG']}; color: {P['TEXT']};
    border: 1px solid {P['BORDER']}; border-radius: {r.RADIUS}px; selection-background-color: {P['BORDER']}; }}
QLineEdit:focus {{ border-color: {P['QUAG']}; }}

/* lists: selected = Raised + 3 px Quag bar + Quag Hi bold; hover = Raised */
QListWidget {{ background: transparent; border: none; outline: none; }}
QListWidget::item {{ padding: {s[2]}px {s[3]}px; border-radius: {r.RADIUS}px;
    border-left: {r.SELECTED_BAR}px solid transparent; }}  /* text: the palette's Text, or the row's own (done = Faint) */
QListWidget::item:hover {{ background: {P['RAISED']}; }}
QListWidget::item:selected {{ background: {P['RAISED']}; color: {P['QUAG_HI']}; border-left-color: {P['QUAG']}; }}

/* tables: small Body headers over a Border line, rows split by Surface, selected = the soft Quag tint */
QTableWidget, QTableView {{ background: transparent; border: none; gridline-color: transparent; outline: none;
    selection-background-color: {_over('BG', 'QUAG', r.SOFT_ALPHA)}; selection-color: {P['TEXT']}; }}
QHeaderView::section {{ background: {P['BG']}; color: {P['BODY']}; font-size: {r.SMALL_PX}px; font-weight: 600;
    padding: {s[2]}px {s[3]}px; border: none; border-bottom: 1px solid {P['BORDER']}; }}
QTableWidget::item, QTableView::item {{ padding: {s[2]}px {s[3]}px; border-bottom: 1px solid {P['SURFACE']}; }}
QTableWidget::item:hover, QTableView::item:hover {{ background: {P['SURFACE']}; }}

/* progress: a 6 px Quag pill on Raised; numbers beside it, never on it */
QProgressBar {{ min-height: {r.PROGRESS_H}px; max-height: {r.PROGRESS_H}px; border: none;
    border-radius: {r.PROGRESS_H // 2}px; background: {P['RAISED']}; }}
QProgressBar::chunk {{ background: {P['QUAG']}; border-radius: {r.PROGRESS_H // 2}px; }}

/* popups (dialogs, palette, help, toasts): Raised, 10 px corners, a Border ring */
QFrame[role="popup"] {{ background: {P['RAISED']}; border: 1px solid {P['BORDER']}; border-radius: {r.RADIUS_LG}px; }}
QFrame[role="popup"] QListWidget::item:selected {{ background: {P['BG']}; }}
QListWidget[role="palette"]::item {{ padding: 0; }}
QFrame[role="toast"] {{ background: {P['RAISED']}; border: 1px solid {P['BORDER']}; border-radius: {r.RADIUS}px; }}

QScrollBar:vertical {{ background: transparent; width: {s[2]}px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: {s[2]}px; margin: 0; }}
QScrollBar::handle {{ background: {P['BORDER']}; border-radius: {s[1]}px; min-height: {s[5]}px; min-width: {s[5]}px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; width: 0; height: 0; }}
"""


def apply(app: QApplication) -> None:
    """Gives the whole app the Quag look (call once, before showing windows)."""
    app.setStyle("Fusion")
    app.setPalette(palette())
    app.setFont(font())
    app.setStyleSheet(stylesheet())
