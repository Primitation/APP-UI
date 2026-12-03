"""A new Quag terminal app (Textual). Read APP-UI/DESIGN.md and STRUCTURE.md before adding UI.
Levels: atoms → molecules (quag.tui) → elements (elements.py) → pages (pages.py)."""
from quag.tui import QuagApp

from . import consts as C
from .pages import Home


class App(QuagApp):
    TITLE = C.APP_NAME
    FIRST_PAGE = Home


def main() -> None:
    App().run()


if __name__ == "__main__":
    main()
