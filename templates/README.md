# New-app templates

Two starting points that already follow DESIGN.md and STRUCTURE.md: the shell, one page with its keymap
(hints, `?` help, Ctrl K palette), one element with its empty state, and a consts file.

| Template | Stack | Uses |
|---|---|---|
| `tui-app/` | Rust · ratatui | its own copy of `quag-theme` in `quag-theme/` |
| `desktop-app/` | Solid · Vite (put Tauri around it for a desktop window) | its own copy of `quag-solid` + `quag.css` in `src/quag/` |

## Start an app

Don't copy a template by hand: the script also puts the app's own Quag copy inside it.

```sh
/home/primitation/APP-UI/tools/new-app.sh desktop ~/code/my-tool --private   # or tui; --private = mascot on
cd ~/code/my-tool
# rename: Cargo.toml `name` / package.json `name`, and the `app` shown in AppHeader
cargo run                     # tui-app
npm install && npm run dev    # desktop-app
```

The templates themselves don't build in place (they have no copy); only the apps made from them do.

- **Private / personal app?** `--private` copies the mascot and, for Rust, turns on `features = ["mascot"]`.
  In Solid, pass it to `EmptyState mascot={…}` (`import mascot from "./quag/quagsire.gif"`). Public apps never show it (DESIGN.md §6).
- **Desktop window:** `npm create tauri-app` style setup, or `cargo tauri init` in the app, pointing at `npm run dev` / `dist/`.
- **Adding UI:** reuse library parts first; new app parts go in `elements`; pages only place elements;
  numbers go in `consts`. A new *generic* part goes into APP-UI (both stacks), then `tools/copy-quag.sh --force`.
  The checklist is at the end of STRUCTURE.md.
