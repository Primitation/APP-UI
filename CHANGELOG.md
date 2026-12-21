# Changelog

One version for the whole of Quag: the C core, the Rust crate, the Solid package, the Python package and
the Unreal plugin. Apps pin it (`tools/new-app.sh`); move to a newer one by changing that one number.

## 0.4.0

- **Several items at once:** the selection rules every stack shares, in the C core (`quag_select_click / move /
  all`, with shared cases): click = only this one, Ctrl-click = in or out, Shift-click = the range from the
  anchor, Shift ↑ ↓ grows it, Ctrl A takes all. Rust `core::Selection`, Python `quag.core.Selection` and the
  Textual `QSelectList`, Qt `List(multi=True)` with `picked()`, Solid `createSelection` (`ListRow` now passes its
  click event and takes `onContextMenu`; `List` takes `multi` and `onKeyDown`), Unreal `QuagCore::SelectClick /
  SelectMove / SelectAll`.
- **Picking lines of a change** (commit or discard part of a file): `quag_pick_range / block / state` — a click
  or a drag flips lines to the opposite of the first one's state; a hunk's handle takes all or none. Solid
  `DiffLine` gets a pick gutter (`pick`, `onPickStart`, `onPickOver`) and `createLinePicks` (click, drag, hunk);
  Rust `atoms::diff_line_pick`; Python `quag.core.pick_*`; Unreal `QuagCore::PickRange / PickBlock / PickState`.
- **An item's menu at a point** (right-click, the Menu key, Shift F10): `quag_menu_place` puts it right of and
  below the point and flips it at the screen's edge. Solid `ContextMenu` (+ `menuAt`, `isMenuKey`), Textual
  `ContextMenu` with `MenuItem`, Qt `context_menu`, Rust `Menu::area_at`, Unreal `QuagCore::MenuPlace`. Solid
  `MenuItem` gets `disabled`.
- **A confirm dialog with choices** ("Leave my changes on main" / "Bring my changes to tides"): Solid
  `ConfirmDialog` takes `choices`, `choice`, `onChoice` (the picked choice has focus, Enter confirms it); Rust
  `ConfirmChoices`; Textual `ConfirmChoices` (dismisses with the index); Qt `ConfirmChoices`.
- STRUCTURE.md §7.2b lists the selection keys; DESIGN.md §8 how several rows, picked lines, an item's menu and
  choices look.

## 0.3.0

- **Labels:** eight colors people pick to mark their own things (blue purple green yellow steel pink teal sand,
  DESIGN.md §2), in the C core (`quag_label_rgb / hex / name / of`, with shared cases) and every stack: Rust
  `core::label_*`, `label_color` and the `atoms::label_dot` atom; Python `quag.core.label_*`, `quag.tui.widgets.label_dot`
  and `quag.qt.widgets.label_dot`; Solid `LABELS`, `labelName`, `labelOf` and the `LabelDot` atom (`.q-label-dot`);
  Unreal `QuagColors::Label`, `QuagCore::LabelName / LabelOf`. Apps save the label's name.
- **Buttons:** a disabled button never looks pressable, whatever its kind (primary and danger included).

## 0.2.0

- **Libraries instead of copies.** Apps depend on a released Quag: a git tag for Rust, `@primitation/quag-solid`
  on GitHub Packages for Solid, a wheel for Python, a zip for the Unreal plugin. `tools/copy-quag.sh` is gone.
- **libquag**, the shared C core: formats, text width / truncate / wrap, keymap rules, grids, button rows,
  progress math, status rules and game helpers, used by Rust, Python and Unreal. `core/cases.tsv` holds the
  cases every stack runs.
- **Python: `quag`**, the C core compiled into one wheel per platform (stable ABI, Python 3.10+), with
  `quag[tui]` (Textual) and `quag[qt]` (PySide6) parts, either or both: the frame, one keymap per page (hints,
  `?` help, Ctrl K commands), buttons and button rows, lists, tables, progress, spinner, toasts, the confirm
  dialog and the empty state. No mascot in Python yet (it can't ship inside `quag`: DESIGN.md §6).
- **Unreal: QuagStyle compiles the C core** (`Public/quag.h`, `Private/libquag/`). Each release has two zips:
  `QuagStyle-vX.zip` (no mascot, any plugin) and `QuagStyle-vX-mascot.zip` (private plugins). `QuagCore.h` gives
  the shared texts and rules as FString helpers; `QuagColors` reads the palette from the core. The delta badge
  now shows `= 0%` (Muted) for no change, like the other stacks, instead of nothing.
- **Breaking (Solid):** the package is `@primitation/quag-solid`; the stylesheet is
  `@primitation/quag-solid/quag.css` and the mascot `@primitation/quag-solid/quagsire.gif`.
- **Rounding:** exact decimal ties round away from zero in every stack (1.25 KiB → `1.3 KiB`); the terminal
  used to show `1.2`.
