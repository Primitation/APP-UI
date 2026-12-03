# APP-UI · Quag

The reference for every UI I build: one look, one way to build it, for terminal, desktop and Unreal.

![pond, the demo app, welcoming you with Quagsire](preview/tui-page-welcome.png)

- **[DESIGN.md](DESIGN.md)**: the look. "Quag": calm, modern, dark only, the Quagsire palette.
- **[STRUCTURE.md](STRUCTURE.md)**: the build. Atom → molecule → element → UI page; reuse library parts first,
  only atoms set colors, pages only place elements, one keymap per page.

| Folder | What |
|---|---|
| `quag-theme/` | Rust / ratatui library (`quag-theme`), its explorer (`cargo run --example explorer`) and tests |
| `quag-theme/solid/` | Solid desktop library + explorer (`npm run dev`), using `quag-theme/solid/web/quag.css` |
| `quag-theme/unreal/QuagStyle/` | Unreal Engine editor plugin (Slate): `FQuagStyle` helpers |
| `templates/` | Starter apps: `tui-app` (Rust) and `desktop-app` (Solid) |
| `tools/` | `new-app.sh` (start an app with its own Quag copy), `copy-quag.sh` (copy Quag into an existing app) |

## Apps own a copy

An app never points at this folder. It holds **its own copy** of the library, made by a script, so it builds on any
machine without APP-UI and can be changed on its own:

```sh
tools/new-app.sh desktop ~/code/my-tool --private   # or tui; --private = personal app, mascot on
tools/copy-quag.sh desktop ~/code/existing-app      # an existing app: copy Quag in (--force replaces it)
```

| Stack | The copy lives in | The app uses it as |
|---|---|---|
| Desktop (Solid) | `src/quag/` (parts + `quag.css`, + mascot if private) | `import "./quag/quag.css"` and `from "quag-solid"` (alias → `src/quag/index.ts`) |
| Terminal (Rust) | `quag-theme/` (the crate, + mascot asset if private) | `quag-theme = { path = "quag-theme" }` |

Each copy has a `QUAG-COPY.md` saying which APP-UI version it came from. A fix every app should get goes into
APP-UI first (both stacks, tests), then into the apps with `copy-quag.sh --force`.

Checks: `cargo test --all-targets` (in `quag-theme/`), `npm test` (in `quag-theme/solid/`).

## Use it with Claude Code

Paste this into `~/.claude/CLAUDE.md` so every app follows Quag. It assumes the repo is cloned at
`/home/primitation/APP-UI`; if it's somewhere else, replace that path everywhere.

```markdown
# UI design (all my apps)
Before building or changing ANY user interface, read and follow `/home/primitation/APP-UI/DESIGN.md` (the look: "Quag", calm & modern, dark only, Quagsire palette) and `/home/primitation/APP-UI/STRUCTURE.md` (the build: atomic system atom → molecule → element → UI; reuse library parts first, only atoms set colors, pages only place elements, numbers in a consts file).
APP-UI is the reference for all my UIs; it's the private GitHub repo `Primitation/APP-UI` (commit / push only when I ask).
- New app: `/home/primitation/APP-UI/tools/new-app.sh desktop|tui <folder> [--private]`. The app gets its OWN copy of Quag (`src/quag/` or `quag-theme/`); never point an app at the APP-UI folder. Existing app without a copy: `tools/copy-quag.sh`.
- Keys: one keymap per page (hints, `?` help and Ctrl K palette read it); use the standard keys of STRUCTURE.md §7.2b, the same in every stack.
- Rust/TUI apps: depend on the app's own copy, `quag-theme = { path = "quag-theme" }`, and use its helpers; never hand-write colors.
- Desktop apps (Windows/Linux, Tauri/web view): use the app's own copy in `src/quag/` (`quag-solid` alias, `.q-*` classes, `var(--q-*)` tokens from `src/quag/quag.css`), per DESIGN.md §8.
- Unreal Engine editor plugins (Slate): copy the `QuagStyle` plugin (`/home/primitation/APP-UI/quag-theme/unreal/QuagStyle`) into the project's `Plugins/` (the project owns that copy too) and use `FQuagStyle` helpers; blend with the editor per DESIGN.md §9 (editor backgrounds, Quag accents only).
- Other stacks: use the exact hex tokens and roles from DESIGN.md.
- Quagsire GIF mascot: ONLY in private/personal apps (`features = ["mascot"]`), placed per DESIGN.md §6. Ask if unsure whether an app is private.
- A part every app should have goes into APP-UI (not only into one app's copy), then re-copy with `copy-quag.sh --force`.
- Changing APP-UI itself: keep both stacks in step, then run `cargo test --all-targets` (in `quag-theme/`) and `npm test` (in `quag-theme/solid/`).
```
