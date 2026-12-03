# quag (Python)

Quag, the house UI style, for Python apps: the shared C core (`libquag`) compiled into the package, plus
parts for Textual (terminal) and Qt / PySide6 (desktop). Install what the app needs:

```sh
tools/py-install.sh v0.2.0 tui        # or: qt · tui qt · nothing = core only
```

Read `DESIGN.md` (the look) and `STRUCTURE.md` (the build) in APP-UI before building UI.
