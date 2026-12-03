# New-app templates

Four starting points that already follow DESIGN.md and STRUCTURE.md: the shell, one page with its keymap
(hints, `?` help, Ctrl K palette), one element with its empty state, and a consts file.

| Template | Stack | Depends on |
|---|---|---|
| `tui-app/` | Rust · ratatui | `quag-theme` (git tag) |
| `desktop-app/` | Solid · Vite (put Tauri around it for a desktop window) | `@primitation/quag-solid` (GitHub Packages) |
| `py-tui-app/` | Python · Textual | `quag[tui]` (git tag) |
| `py-qt-app/` | Python · Qt (PySide6) | `quag[qt]` (git tag) |

## Start an app

```sh
/home/primitation/APP-UI/tools/setup-machine.sh                  # once per machine (private repo + packages)
/home/primitation/APP-UI/tools/new-app.sh desktop ~/code/my-tool --private   # or tui, py-tui, py-qt
cd ~/code/my-tool
# rename: Cargo.toml / package.json / pyproject.toml `name`, and the app name shown in the header
cargo run                     # tui-app
npm install && npm run dev    # desktop-app
uv run my-tool                # py-tui-app, py-qt-app (tests: uv run pytest)
```

The script copies the template and pins the newest Quag release (`--version X.Y.Z` for another). Inside APP-UI the
templates use the local library instead, so CI builds them as they are; the apps made from them never point here.

- **Move to a newer Quag:** change the one version (the Cargo tag, the npm version, the `@vX.Y.Z` of the Python
  dependency) and rebuild. `CHANGELOG.md` says what changed.
- **Private / personal app?** `--private` turns the mascot on: Rust `features = ["mascot"]`; Solid
  `import mascot from "@primitation/quag-solid/quagsire.gif"` for `EmptyState mascot={…}`. Not in Python yet.
  Public apps never show it (DESIGN.md §6).
- **No C compiler** on the machine (Python apps build libquag while installing): `tools/py-install.sh vX.Y.Z tui|qt`
  installs the release's prebuilt wheel into the venv instead.
- **Desktop window:** `npm create tauri-app` style setup, or `cargo tauri init` in the app, pointing at `npm run dev` / `dist/`.
- **Adding UI:** reuse library parts first; new app parts go in `elements`; pages only place elements;
  numbers go in `consts`. A new *generic* part goes into APP-UI (every stack), then into a release.
  The checklist is at the end of STRUCTURE.md.
