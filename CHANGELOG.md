# Changelog

One version for the whole of Quag: the C core, the Rust crate, the Solid package, the Python package and
the Unreal plugin. Apps pin it (`tools/new-app.sh`); move to a newer one by changing that one number.

## 0.2.0

- **Libraries instead of copies.** Apps depend on a released Quag: a git tag for Rust, `@primitation/quag-solid`
  on GitHub Packages for Solid, a wheel for Python, a zip for the Unreal plugin. `tools/copy-quag.sh` is gone.
- **libquag**, the shared C core: formats, text width / truncate / wrap, keymap rules, grids, button rows,
  progress math, status rules and game helpers, used by Rust, Python and Unreal. `core/cases.tsv` holds the
  cases every stack runs.
- **Breaking (Solid):** the package is `@primitation/quag-solid`; the stylesheet is
  `@primitation/quag-solid/quag.css` and the mascot `@primitation/quag-solid/quagsire.gif`.
- **Rounding:** exact decimal ties round away from zero in every stack (1.25 KiB → `1.3 KiB`); the terminal
  used to show `1.2`.
