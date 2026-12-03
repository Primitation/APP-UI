# quag (Python)

Quag, the house UI style, for Python apps: the shared C core (libquag) compiled into the package, with parts for
Textual (terminal) and Qt / PySide6 (desktop). An app installs what it needs: `quag[tui]`, `quag[qt]`, both
(`quag[tui,qt]`), or the core alone (`quag`). Read `DESIGN.md` (the look) and `STRUCTURE.md` (the build) in APP-UI
before building UI.

## In an app

`tools/new-app.sh py-tui <folder>` (or `py-qt`) starts one. By hand, in the app's `pyproject.toml`:

```toml
dependencies = ["quag[tui] @ git+https://github.com/Primitation/APP-UI@v0.2.0#subdirectory=quag-theme/python"]
```

Installing builds libquag (a few small C files: gcc / clang / MSVC). On a machine without a C compiler, install the
release's prebuilt wheel instead (Python 3.10+, Linux x86_64 and Windows x64): `tools/py-install.sh v0.2.0 tui`.

```python
# Textual
from quag.core import Binding, Keymap
from quag.keys import standard          # Ctrl K (commands), ? (help), Esc (back)
from quag.tui import QuagApp, QuagPage, EmptyState, ConfirmDialog, toast

class Tasks(QuagPage):
    APP, TITLE_TEXT = "pond", "Tasks"
    KEYMAP = Keymap([
        Binding("n", "new task", "Act", hint="new", command="New task", action="new"),
        Binding("del", "delete (asks first)", "Act", command="Delete task", action="delete", danger=True),
        *standard(),
    ])
    def compose_page(self):
        yield EmptyState("Nothing here yet.", "Press n to add a task.", key="n")
    def action_new(self): ...
    def action_delete(self):
        self.app.push_screen(ConfirmDialog("Delete task?", "It will be gone.", "Delete"), lambda ok: ...)

class Pond(QuagApp):
    FIRST_PAGE = Tasks
```

```python
# Qt
from quag.qt import QuagPage, List, run

class Tasks(QuagPage):
    APP, TITLE_TEXT = "pond", "Tasks"
    KEYMAP = ...                         # the same keymap
    def build(self, body):
        self.list = List(["Write README", "Fix the build"])
        body.addWidget(self.list, 1)
    def first_focus(self):
        return self.list

run(Tasks)
```

One keymap per page: the status bar hints, the `?` help and the Ctrl K palette read it, and a key runs its binding's
`action_<id>`. A `ButtonRow` button with the same action runs the same method. Colors live in `quag.tui.theme` and
`quag.qt.theme` only, taken from the core palette.

`quag.core` has the shared texts and rules, the same in every stack: `fmt_bytes(1280)` → `1.3 KiB`, `fmt_age`,
`fmt_uptime`, `fmt_num`, `fmt_delta`, `fmt_freshness`, `short_id`, `fmt_secret`, `width`, `truncate`, `wrap`,
`RunState`, `usage_status`, `grid_move`, progress math, `shares`, `ruler_step`, `nudge_point`, the palette (`PALETTE`,
`Color`) and the spinner (`ticks`, `spinner`).

No mascot in Python yet: it can't ship inside `quag` (DESIGN.md §6).

## Working on it (inside APP-UI)

```sh
cd quag-theme/python
python -m venv .venv && .venv/bin/pip install -e ".[tui,qt,test]"
.venv/bin/pytest            # core/cases.tsv, the core, the Textual and Qt parts (Qt offscreen)
```
