"""The shared core of Quag (libquag, C), for Python.

Everything that isn't drawing: palette, motion, formats, text width / truncate / wrap, keymap rules, grids,
button rows, progress math, status rules and the game-design helpers. Rust, Unreal and this package run the
same C, and the Solid TypeScript is held to it by the shared cases (core/cases.tsv), so every stack prints the
same text and moves the same way. The Textual (`quag.tui`) and Qt (`quag.qt`) parts are built on this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Callable, Iterable, Sequence

from ._core import ffi, lib

__all__ = [
    "Color", "PALETTE", "Status", "SizeClass", "Dir", "RunKind", "RunState",
    "TICK_MS", "SPINNER_FRAMES", "STALE_AFTER_SECS", "EIGHTHS",
    "version", "rgb", "nearest_256", "LABEL_COUNT", "label_hex", "label_name", "label_of", "ticks", "ticks_in", "spinner", "size_class",
    "width", "chars", "truncate", "wrap", "contains_fold",
    "fmt_bytes", "fmt_bytes_of", "fmt_age", "fmt_uptime", "fmt_num", "fmt_delta", "fmt_freshness",
    "short_id", "fmt_secret",
    "Binding", "Keymap", "key_matches", "BUTTONS", "BUTTON", "ActionButton", "ButtonRow",
    "grid_move", "grid_cols", "button_step", "button_press",
    "select_click", "select_move", "select_all", "pick_range", "pick_block", "pick_state", "Selection", "menu_place",
    "progress_cells", "progress_halves", "progress_eighths", "step_segments", "step_halves", "usage_status",
    "shares", "ruler_step", "nudge_point",
]

TICK_MS: int = lib.QUAG_TICK_MS
SPINNER_FRAMES: int = lib.QUAG_SPINNER_FRAMES
STALE_AFTER_SECS: int = lib.QUAG_STALE_AFTER_SECS
EIGHTHS: int = lib.QUAG_EIGHTHS


# ───────────── plumbing ─────────────

class _View:
    """A str as the core's (pointer, length) view. It owns the memory the view points to, so a `_View` must
    stay alive (a local variable) until the C call returns: never pass `_View(s).c` of a temporary."""

    __slots__ = ("data", "buf", "_p")

    def __init__(self, s: str) -> None:
        self.data = s.encode("utf-8")
        self.buf = ffi.new("char[]", self.data)
        self._p = ffi.new("quag_str *", {"ptr": self.buf, "len": len(self.data)})

    @property
    def c(self):
        return self._p[0]


def _text(call: Callable[[object, int], int]) -> str:
    """A core function that writes text into a buffer and returns the length it needs."""
    buf = ffi.new("char[]", 64)
    n = call(buf, 64)
    if n >= 64:
        buf = ffi.new("char[]", n + 1)
        n = call(buf, n + 1)
    return ffi.unpack(buf, n).decode("utf-8", "replace")


def _str(p) -> str:
    return ffi.string(p).decode("utf-8") if p != ffi.NULL else ""


# ───────────── palette, status, motion, layout ─────────────

class Color(IntEnum):
    """The palette (DESIGN.md §2), in the core's order."""

    BG = 0
    SURFACE = 1
    RAISED = 2
    BORDER = 3
    TEXT = 4
    MUTED = 5
    FAINT = 6
    QUAG = 7
    QUAG_HI = 8
    BODY = 9
    GILL = 10
    GILL_DEEP = 11
    NAVY = 12
    OK = 13
    WARN = 14
    ERR = 15

    @property
    def hex(self) -> str:
        """`#84D6F7`"""
        return _str(lib.quag_color_hex(self.value))

    @property
    def rgb(self) -> int:
        """0x84D6F7"""
        return int(lib.quag_rgb(self.value))


#: name → `#RRGGBB`, e.g. PALETTE["QUAG"] == "#84D6F7"
PALETTE: dict[str, str] = {c.name: c.hex for c in Color}


class Status(IntEnum):
    """Only for real states, never decoration. Functions return None for "no status" (neutral)."""

    OK = 1
    WARN = 2
    ERR = 3
    INFO = 4

    @property
    def icon(self) -> str:
        """✓ ! ✗ i: meaning never relies on color alone."""
        return _str(lib.quag_status_icon(self.value))

    @property
    def color(self) -> Color:
        return Color(int(lib.quag_status_color(self.value)))


def _status(code: int) -> Status | None:
    return Status(int(code)) if code else None


class SizeClass(IntEnum):
    """Wide ≥ 120 columns, Medium ≥ 80, else Narrow (STRUCTURE.md §6)."""

    NARROW = 0
    MEDIUM = 1
    WIDE = 2


class Dir(IntEnum):
    UP = 0
    DOWN = 1
    LEFT = 2
    RIGHT = 3


_KEY_DIRS = {"↑": Dir.UP, "↓": Dir.DOWN, "←": Dir.LEFT, "→": Dir.RIGHT,
             "up": Dir.UP, "down": Dir.DOWN, "left": Dir.LEFT, "right": Dir.RIGHT}


def _dir(d: Dir | str) -> int:
    return int(d if isinstance(d, Dir) else _KEY_DIRS.get(d, -1))


def version() -> str:
    """The core's version (one version for all of Quag)."""
    return _str(lib.quag_version())


def rgb(c: Color) -> int:
    return int(lib.quag_rgb(int(c)))


def nearest_256(rgb_value: int) -> int:
    """The nearest xterm-256 color, for terminals without truecolor."""
    return int(lib.quag_nearest_256(rgb_value))


LABEL_COUNT: int = 8


def label_hex(i: int) -> str:
    """Label color `i` (blue … sand) as "#RRGGBB"; "" when out of range. Labels mark people's own things."""
    return _str(lib.quag_label_hex(i)) if 0 <= i < LABEL_COUNT else ""


def label_name(i: int) -> str:
    """"pink" ("" when out of range): what an app saves."""
    return _str(lib.quag_label_name(i)) if 0 <= i < LABEL_COUNT else ""


def label_of(name: str) -> int | None:
    """The label with this name (any case), None when there is none."""
    v = _View(name)
    i = int(lib.quag_label_of(v.c))
    return i if i >= 0 else None


def ticks(elapsed_ms: int) -> int:
    """Ticks after `elapsed_ms` of a clock (never count redraws). One tick = 80 ms."""
    return int(lib.quag_ticks(elapsed_ms))


def ticks_in(ms: int) -> int:
    return int(lib.quag_ticks_in(ms))


def spinner(tick: int) -> str:
    """The braille spinner frame for `tick`: one turn in 0.8 s."""
    return _str(lib.quag_spinner(tick))


def size_class(cols: int) -> SizeClass:
    return SizeClass(int(lib.quag_size_class_of(cols)))


# ───────────── text ─────────────

def width(s: str) -> int:
    """Terminal cells the text takes (wide CJK / emoji = 2, combining marks = 0)."""
    v = _View(s)
    return int(lib.quag_width(v.c))


def chars(s: str) -> int:
    v = _View(s)
    return int(lib.quag_chars(v.c))


def truncate(s: str, room: int) -> str:
    """The overflow rule: cut to `room` cells, ending with `…`."""
    v = _View(s)
    ell = ffi.new("bool *")
    keep = lib.quag_truncate(v.c, room, ell)
    return v.data[:keep].decode("utf-8") + ("…" if ell[0] else "")


def wrap(s: str, width: int) -> list[str]:
    """Word-wrapped lines of at most `width` cells (a longer word gets a line of its own)."""
    v = _View(s)
    lines = ffi.new("quag_span[]", 16)
    n = lib.quag_wrap(v.c, width, lines, 16)
    if n > 16:
        lines = ffi.new("quag_span[]", n)
        n = lib.quag_wrap(v.c, width, lines, n)
    return [v.data[sp.start:sp.start + sp.len].decode("utf-8") for sp in lines[0:n]]


def contains_fold(hay: str, needle: str) -> bool:
    """`needle` in `hay`, ignoring case (ASCII and Latin-1 letters: É = é)."""
    h, n = _View(hay), _View(needle)
    return bool(lib.quag_contains_fold(h.c, n.c))


# ───────────── formats ─────────────

def fmt_bytes(n: int) -> str:
    """`512 B`, `8.5 KiB`, `412 MiB`, `1.4 GiB`."""
    return _text(lambda o, c: lib.quag_fmt_bytes(o, c, n))


def fmt_bytes_of(used: int, limit: int) -> str:
    """`412 / 512 MiB` (the limit's unit)."""
    return _text(lambda o, c: lib.quag_fmt_bytes_of(o, c, used, limit))


def fmt_age(secs: int) -> str:
    """`now`, `12s ago`, `3m ago`, `2h ago`, `4d ago`."""
    return _text(lambda o, c: lib.quag_fmt_age(o, c, secs))


def fmt_uptime(secs: int) -> str:
    """`45s`, `12m`, `3h 20m`, `2d 4h`."""
    return _text(lambda o, c: lib.quag_fmt_uptime(o, c, secs))


def fmt_num(v: float, unit: str = "") -> str:
    """`0.25 s`, `12.5 ms`, `144 fps`."""
    u = _View(unit)
    return _text(lambda o, c: lib.quag_fmt_num(o, c, v, u.c))


def fmt_delta(change: float, higher_is_better: bool = True) -> tuple[str, Status | None]:
    """`▲ +12.0%` with OK (went the good way) / ERR, or `= 0%` with None."""
    return _text(lambda o, c: lib.quag_fmt_delta(o, c, change)), _status(lib.quag_delta_status(change, higher_is_better))


def fmt_freshness(age_secs: int, stale_after: int = STALE_AFTER_SECS) -> tuple[str, Status | None]:
    """`updated 3s ago` (None) or `stale 45s` (WARN)."""
    text = _text(lambda o, c: lib.quag_fmt_freshness(o, c, age_secs, stale_after))
    return text, _status(lib.quag_freshness_status(age_secs, stale_after))


def short_id(id_: str) -> str:
    """An id or digest shortened to 12 characters, `sha256:` dropped."""
    v = _View(id_)
    sp = lib.quag_short_id(v.c)
    return v.data[sp.start:sp.start + sp.len].decode("utf-8")


def fmt_secret(value: str) -> str:
    """`••••••••3f9a`"""
    v = _View(value)
    return _text(lambda o, c: lib.quag_fmt_secret(o, c, v.c))


class RunKind(IntEnum):
    RUNNING = 0
    STARTING = 1
    STOPPING = 2
    RESTARTING = 3
    STOPPED = 4
    PAUSED = 5
    EXITED = 6    # n = exit code
    FLAPPING = 7  # n = restarts in the window


@dataclass(frozen=True)
class RunState:
    """A container / service / job. Stopped is not an error; only crashes are."""

    kind: RunKind
    n: int = 0

    @property
    def label(self) -> str:
        """`running`, `exited 0`, `crashed 137`, `restarted 5×`."""
        return _text(lambda o, c: lib.quag_fmt_run(o, c, int(self.kind), self.n))

    @property
    def status(self) -> Status | None:
        return _status(lib.quag_run_status(int(self.kind), self.n))

    @property
    def busy(self) -> bool:
        return bool(lib.quag_run_busy(int(self.kind)))

    @property
    def up(self) -> bool:
        return bool(lib.quag_run_up(int(self.kind)))


# ───────────── keymap: the keys of a page, written once ─────────────

@dataclass(frozen=True)
class Binding:
    """One key of a page. The status bar shows the ones with a `hint`, the command palette the ones with a
    `command`, the help all of them by `group`; the page matches keys with `Keymap.find`."""

    key: str       # what's displayed: "ctrl+k", "↑ ↓" (space-separated alternatives)
    what: str      # the help text
    group: str     # help section
    hint: str = ""
    command: str = ""
    action: str = ""
    danger: bool = False


def key_matches(binding_key: str, key: str) -> bool:
    """`key` is the binding's key or one of its space-separated alternatives."""
    b, k = _View(binding_key), _View(key)
    return bool(lib.quag_key_matches(b.c, k.c))


class Keymap:
    """The keys of a page. Three views read it (hints, help, palette), so they can't drift apart."""

    def __init__(self, bindings: Iterable[Binding]) -> None:
        self.bindings: tuple[Binding, ...] = tuple(bindings)
        self._views = [[_View(getattr(b, f)) for f in ("key", "what", "group", "hint", "command", "action")]
                       for b in self.bindings]
        self._c = ffi.new("quag_binding[]", max(1, len(self.bindings)))
        for i, (b, v) in enumerate(zip(self.bindings, self._views, strict=True)):
            row = self._c[i]
            row.key, row.what, row.group, row.hint, row.command, row.action = (x.c for x in v)
            row.danger = b.danger

    def __iter__(self):
        return iter(self.bindings)

    def __len__(self) -> int:
        return len(self.bindings)

    def _indexes(self, call: Callable[[object, int], int]) -> list[int]:
        out = ffi.new("size_t[]", 32)
        n = call(out, 32)
        if n > 32:
            out = ffi.new("size_t[]", n)
            n = call(out, n)
        return [int(i) for i in out[0:n]]

    def find(self, key: str) -> Binding | None:
        """The binding `key` belongs to (its key or one of its alternatives)."""
        k = _View(key)
        i = lib.quag_keymap_find(self._c, len(self.bindings), k.c)
        return self.bindings[i] if i >= 0 else None

    def hints(self) -> list[tuple[str, str]]:
        """(key, hint) for the status bar, in order."""
        idx = self._indexes(lambda o, m: lib.quag_keymap_hints(self._c, len(self.bindings), o, m))
        return [(self.bindings[i].key, self.bindings[i].hint) for i in idx]

    def commands(self, query: str = "") -> list[Binding]:
        """Commands whose name contains `query` (ignoring case), danger ones last."""
        q = _View(query)
        return [self.bindings[i] for i in self._indexes(lambda o, m: lib.quag_keymap_commands(self._c, len(self.bindings), q.c, o, m))]

    def groups(self) -> list[tuple[str, list[Binding]]]:
        """(group, its bindings) in first-seen order, for the help."""
        firsts = self._indexes(lambda o, m: lib.quag_keymap_groups(self._c, len(self.bindings), o, m))
        return [(self.bindings[i].group, [b for b in self.bindings if b.group == self.bindings[i].group]) for i in firsts]


#: The keys of a row of buttons, for the help of any page that has one.
BUTTONS = Binding("← → enter", "in a row of buttons: pick one, press it", "Buttons")
#: The same for a single button.
BUTTON = Binding("enter", "press the focused button", "Buttons")


@dataclass(frozen=True)
class ActionButton:
    """One button of a row, written once: what it says, what it does (a keymap action), how it looks."""

    label: str
    action: str
    kind: str = "secondary"  # primary | secondary | danger | ghost


class ButtonRow:
    """A row of buttons the keyboard can use, from the same table it's drawn from. Enter runs the focused
    button's action through the same code as its key."""

    def __init__(self, buttons: Sequence[ActionButton]) -> None:
        self.buttons = tuple(buttons)

    def step(self, i: int, key: Dir | str) -> int:
        """The focused index after `key` (← → move, stopping at the ends; anything else keeps it)."""
        d = _dir(key)
        return int(lib.quag_button_step(i, len(self.buttons), d if d in (Dir.LEFT, Dir.RIGHT) else Dir.UP))

    def press(self, i: int) -> str | None:
        """The action of the focused button (a stale index presses the last)."""
        k = lib.quag_button_press(i, len(self.buttons))
        return self.buttons[k].action if k >= 0 else None


# ───────────── navigation ─────────────

def grid_move(i: int, d: Dir | str, cols: int, n: int) -> int:
    """Where an arrow moves the selection in `n` tiles laid out in `cols` columns."""
    return int(lib.quag_grid_move(i, _dir(d), cols, n))


def grid_cols(width_: int, tile: int, gap: int) -> int:
    return int(lib.quag_grid_cols(width_, tile, gap))


# ───────────── selection: several items of a list, lines of a diff ─────────────

_NONE = (1 << 64) - 1  # an anchor past every list: none


def _mask(sel: Sequence[bool]):
    return ffi.new("uint8_t[]", [1 if s else 0 for s in sel] or [0])


def _back(m, n: int) -> list[bool]:
    return [bool(m[i]) for i in range(n)]


def select_click(sel: Sequence[bool], anchor: int | None, i: int, toggle: bool = False, range_: bool = False) -> tuple[list[bool], int | None]:
    """A click on item `i`: only it; with `toggle` (Ctrl) in or out; with `range_` (Shift) from the anchor.
    Returns the new selection and anchor."""
    m = _mask(sel)
    a = int(lib.quag_select_click(m, len(sel), _NONE if anchor is None else anchor, i, (1 if toggle else 0) | (2 if range_ else 0)))
    return _back(m, len(sel)), (None if a == _NONE else a)


def select_move(sel: Sequence[bool], anchor: int | None, cursor: int, delta: int, extend: bool) -> tuple[list[bool], int]:
    """↑ ↓ by `delta`; with `extend` (Shift) the selection runs from the anchor. Returns it and the new cursor."""
    m = _mask(sel)
    c = int(lib.quag_select_move(m, len(sel), _NONE if anchor is None else anchor, cursor, delta, extend))
    return _back(m, len(sel)), c


def select_all(sel: Sequence[bool]) -> list[bool]:
    m = _mask(sel)
    lib.quag_select_all(m, len(sel))
    return _back(m, len(sel))


def pick_range(picked: Sequence[bool], pickable: Sequence[bool], start: int, end: int) -> list[bool]:
    """A click or drag over diff lines: each pickable line between them takes the opposite of `start`'s state."""
    m, p = _mask(picked), _mask(pickable)
    lib.quag_pick_range(m, p, min(len(picked), len(pickable)), start, end)
    return _back(m, len(picked))


def pick_block(picked: Sequence[bool], pickable: Sequence[bool], start: int, end: int) -> list[bool]:
    """A hunk's handle: all its pickable lines picked → none, else all."""
    m, p = _mask(picked), _mask(pickable)
    lib.quag_pick_block(m, p, min(len(picked), len(pickable)), start, end)
    return _back(m, len(picked))


def pick_state(picked: Sequence[bool], pickable: Sequence[bool], start: int, end: int) -> str:
    """"none", "some" or "all" of the pickable lines between `start` and `end` (a checkbox's state)."""
    s = int(lib.quag_pick_state(_mask(picked), _mask(pickable), min(len(picked), len(pickable)), start, end))
    return ("none", "some", "all")[s]


class Selection:
    """The selection of a list that can hold several items: which are selected, the anchor of Shift ranges and
    the cursor. Keep one per list; `resize` when the items change. Same rules as every Quag stack."""

    def __init__(self, n: int = 0) -> None:
        self.sel: list[bool] = [False] * n
        self.anchor: int | None = None
        self.cursor = 0

    def resize(self, n: int) -> None:
        self.sel = (self.sel + [False] * n)[:n]
        self.cursor = min(self.cursor, max(0, n - 1))
        if self.anchor is not None and self.anchor >= n:
            self.anchor = None

    def click(self, i: int, toggle: bool = False, range_: bool = False) -> None:
        self.sel, self.anchor = select_click(self.sel, self.anchor, i, toggle, range_)
        if 0 <= i < len(self.sel):
            self.cursor = i

    def step(self, delta: int, extend: bool = False) -> None:
        """↑ ↓, and Shift ↑ ↓ with `extend`."""
        anchor = self.cursor if self.anchor is None else self.anchor
        self.sel, self.cursor = select_move(self.sel, anchor, self.cursor, delta, extend)
        self.anchor = anchor if extend else self.cursor

    def all(self) -> None:
        self.sel = select_all(self.sel)

    def clear(self) -> None:
        self.sel = [False] * len(self.sel)

    def is_selected(self, i: int) -> bool:
        return 0 <= i < len(self.sel) and self.sel[i]

    def items(self) -> list[int]:
        """The selected items, in order."""
        return [i for i, s in enumerate(self.sel) if s]


def menu_place(at: tuple[float, float], size: tuple[float, float], screen: tuple[float, float]) -> tuple[float, float]:
    """Where a menu opened at a point goes (right-click, or the Menu key under the item): right of and below
    it, flipped when it doesn't fit, inside the screen. Any unit: cells or pixels."""
    x, y = ffi.new("double *"), ffi.new("double *")
    lib.quag_menu_place(at[0], at[1], size[0], size[1], screen[0], screen[1], x, y)
    return float(x[0]), float(y[0])


def button_step(i: int, n: int, d: Dir | str) -> int:
    return int(lib.quag_button_step(i, n, _dir(d)))


def button_press(i: int, n: int) -> int | None:
    k = lib.quag_button_press(i, n)
    return int(k) if k >= 0 else None


# ───────────── progress ─────────────

def progress_cells(fraction: float, width_: int) -> int:
    return int(lib.quag_progress_cells(fraction, width_))


def progress_halves(fraction: float, width_: int) -> int:
    return int(lib.quag_progress_halves(fraction, width_))


def progress_eighths(fraction: float, width_: int) -> int:
    return int(lib.quag_progress_eighths(fraction, width_))


def step_segments(total: int, width_: int) -> list[tuple[int, int]]:
    """Each step's (x, width) in a bar `width_` wide, 1 cell between steps."""
    n = max(total, 1)
    out = ffi.new("quag_span[]", n)
    lib.quag_step_segments(total, width_, out, n)
    return [(int(s.start), int(s.len)) for s in out[0:n]]


def step_halves(i: int, done: int, current: float, w: int) -> int:
    return int(lib.quag_step_halves(i, done, current, w))


def usage_status(ratio: float) -> Status | None:
    """WARN from 80 %, ERR at or over the limit."""
    return _status(lib.quag_usage_status(ratio))


# ───────────── game design ─────────────

def shares(weights: Sequence[float]) -> list[float]:
    """Each weight's share of the total (0–1)."""
    n = len(weights)
    w = ffi.new("double[]", list(weights) or [0.0])
    out = ffi.new("double[]", max(n, 1))
    lib.quag_shares(w, out, n)
    return [float(x) for x in out[0:n]]


def ruler_step(span: float, ticks_: float) -> float:
    """A "nice" step (1, 2, 5 × 10ⁿ) for `span` shown with about `ticks_` labels."""
    return float(lib.quag_ruler_step(span, ticks_))


def nudge_point(points: Sequence[tuple[float, float]], i: int, dx: float, dy: float,
                x_range: tuple[float, float], y_range: tuple[float, float]) -> list[tuple[float, float]]:
    """Key `i` moved by (dx, dy), kept between its neighbours on x and inside the ranges (a new list)."""
    n = len(points)
    xy = ffi.new("double[]", [v for p in points for v in p] or [0.0])
    lib.quag_nudge_point(xy, n, i, dx, dy, ffi.new("double[2]", list(x_range)), ffi.new("double[2]", list(y_range)))
    return [(float(xy[2 * k]), float(xy[2 * k + 1])) for k in range(n)]
