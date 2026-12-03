"""A new Quag desktop app (Qt / PySide6). Read APP-UI/DESIGN.md (§8) and STRUCTURE.md before adding UI.
Levels: atoms → molecules (quag.qt) → elements (elements.py) → pages (pages.py)."""
import sys

from quag.qt import run

from .pages import Home


def main() -> int:
    return run(Home)


if __name__ == "__main__":
    sys.exit(main())
