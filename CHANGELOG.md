# Changelog

One version for the whole of Quag: the C core, the Rust crate, the Solid package, the Python package and
the Unreal plugin. Apps pin it (`tools/new-app.sh`); move to a newer one by changing that one number.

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
