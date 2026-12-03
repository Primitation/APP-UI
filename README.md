# APP-UI · Quag

The reference for every UI I build: one look, one way to build it, for terminal, desktop and Unreal.

![pond, the demo app, welcoming you with Quagsire](preview/tui-page-welcome.png)

- **[DESIGN.md](DESIGN.md)**: the look. "Quag": calm, modern, dark only, the Quagsire palette.
- **[STRUCTURE.md](STRUCTURE.md)**: the build. Atom → molecule → element → UI page; reuse library parts first,
  only atoms set colors, pages only place elements, one keymap per page.

| Folder | What |
|---|---|
| `quag-theme/core/` | **libquag**, the shared C core (formats, text, keymap rules, grids, progress, status rules) and `cases.tsv`, the cases every stack runs |
| `quag-theme/` | Rust / ratatui library (`quag-theme`, built on libquag), its explorer (`cargo run --example explorer`) and tests |
| `quag-theme/solid/` | Solid desktop library `@primitation/quag-solid` + explorer (`npm run dev`), with `web/quag.css` |
| `quag-theme/python/` | Python package `quag` (libquag compiled in) with `quag[tui]` (Textual) and `quag[qt]` (PySide6) |
| `quag-theme/unreal/QuagStyle/` | Unreal Engine editor plugin (Slate): `FQuagStyle` and `QuagCore` helpers, built on libquag |
| `templates/` | Starter apps: `tui-app` (Rust), `desktop-app` (Solid), `py-tui-app` (Textual), `py-qt-app` (Qt) |
| `tools/` | `new-app.sh` (start an app), `bump.sh` (a new version), `setup-machine.sh` (once per machine), `py-install.sh`, `unreal-plugin.sh` |

## Apps depend on a release

An app never points at this folder and never holds a copy. It depends on a **released** Quag by its version number,
like any library, so it builds on any machine and moves to a newer Quag by changing that one number:

| Stack | In the app | Comes from |
|---|---|---|
| Terminal (Rust) | `quag-theme = { git = "https://github.com/Primitation/APP-UI", tag = "v0.2.0" }` | the git tag |
| Desktop (Solid) | `"@primitation/quag-solid": "0.2.0"` · `import "@primitation/quag-solid/quag.css"` | GitHub Packages (npm) |
| Python | `"quag[tui] @ git+https://github.com/Primitation/APP-UI@v0.2.0#subdirectory=quag-theme/python"` (or `[qt]`, `[tui,qt]`) | the git tag (compiles libquag); prebuilt wheels: `tools/py-install.sh` |
| Unreal | `QuagStyle-v0.2.0.zip` (or `-mascot.zip`) unzipped into `Plugins/` | the GitHub release |
| Anything else (C, C++…) | `libquag-v0.2.0-{linux-x86_64.tar.gz,windows-x64.zip}`: `quag.h` + static and shared library | the GitHub release |

```sh
tools/setup-machine.sh                               # once per machine: access to the private repo and its packages
tools/new-app.sh desktop ~/code/my-tool --private    # or tui, py-tui, py-qt; pins the newest release
```

`--private` = a personal app: the Quagsire mascot is on (DESIGN.md §6; Rust and Solid, not Python yet).

## Versions and releases

One version for everything (`VERSION`; the tests check that every package says the same). Work happens on `dev`;
CI checks every stack on each push. To release:

1. `tools/bump.sh 0.3.0` on `dev`, then write its `CHANGELOG.md` section, commit, push.
2. Open a pull request `dev` → `main`: it runs CI and a release dry run (everything built, nothing published).
3. Merge it: `release.yml` tags `v0.3.0`, publishes `@primitation/quag-solid` and creates the GitHub release with the
   Python wheels, libquag and the Unreal zips. A merge without a new `VERSION` releases nothing.

Checks: `cargo test --all-targets` (in `quag-theme/`), `npm test` (in `quag-theme/solid/`), `pytest` (in
`quag-theme/python/`, after `pip install -e ".[tui,qt,test]"`), `ctest` for the C core (`quag-theme/core/`).

## Use it with Claude Code

Paste this into `~/.claude/CLAUDE.md` so every app follows Quag. It assumes the repo is cloned at
`/home/primitation/APP-UI`; if it's somewhere else, replace that path everywhere.

```markdown
# UI design (all my apps)
Before building or changing ANY user interface, read and follow `/home/primitation/APP-UI/DESIGN.md` (the look: "Quag", calm & modern, dark only, Quagsire palette) and `/home/primitation/APP-UI/STRUCTURE.md` (the build: atomic system atom → molecule → element → UI; reuse library parts first, only atoms set colors, pages only place elements, numbers in a consts file).
APP-UI is the reference for all my UIs; it's the private GitHub repo `Primitation/APP-UI` (commit / push only when I ask). Work there happens on `dev`; merging `dev` → `main` with a new VERSION publishes a release.
- New app: `/home/primitation/APP-UI/tools/new-app.sh desktop|tui|py-tui|py-qt <folder> [--private]`. Apps depend on a released Quag by its version (a git tag or package), never on a path into APP-UI and never on a copy; to update, change that one version.
- Keys: one keymap per page (hints, `?` help and Ctrl K palette read it); use the standard keys of STRUCTURE.md §7.2b, the same in every stack.
- Rust/TUI apps: `quag-theme = { git = "https://github.com/Primitation/APP-UI", tag = "vX.Y.Z" }` and use its helpers; never hand-write colors.
- Desktop apps (Windows/Linux, Tauri/web view): `@primitation/quag-solid` from GitHub Packages (`.q-*` classes, `var(--q-*)` tokens from `@primitation/quag-solid/quag.css`), per DESIGN.md §8.
- Python apps: `quag[tui]` (Textual) and/or `quag[qt]` (PySide6) from the release tag (`quag[tui] @ git+https://github.com/Primitation/APP-UI@vX.Y.Z#subdirectory=quag-theme/python`); use `quag.tui` / `quag.qt` parts and `quag.core` for formats and rules.
- Unreal Engine editor plugins (Slate): unzip the release's `QuagStyle-vX.Y.Z.zip` (`-mascot.zip` for private plugins) into the project's `Plugins/` and use the `FQuagStyle` / `QuagCore` helpers; blend with the editor per DESIGN.md §9 (editor backgrounds, Quag accents only).
- Other stacks: libquag from the release (C API, `quag.h`), or the exact hex tokens and roles from DESIGN.md.
- Quagsire GIF mascot: ONLY in private/personal apps (Rust `features = ["mascot"]`, Solid's `quagsire.gif`, Unreal's `-mascot` zip; none in Python yet), placed per DESIGN.md §6. Ask if unsure whether an app is private.
- A part every app should have goes into APP-UI (every stack; shared logic into the C core with lines in `core/cases.tsv`), then into a release; apps get it by moving to that version.
- Changing APP-UI itself: keep the stacks in step, then run `cargo test --all-targets` (in `quag-theme/`), `npm test` (in `quag-theme/solid/`) and `pytest` (in `quag-theme/python/`); CI runs all of them on every push to `dev`.
```
