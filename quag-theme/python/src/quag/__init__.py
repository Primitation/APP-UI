"""Quag, the house UI style, for Python apps.

- `quag.core`: the shared core (libquag, C): palette, formats, keymap rules, grids, progress math…
- `quag.tui`:  Textual parts            (pip install "quag[tui]")
- `quag.qt`:   Qt (PySide6) parts       (pip install "quag[qt]")
- `quag.mascot`: the Quagsire GIF, for private / personal apps only (DESIGN.md §6)

Read DESIGN.md (the look) and STRUCTURE.md (the build) in APP-UI before building UI.
"""
from . import core
from .core import PALETTE, Binding, Color, Keymap, Status

__version__ = core.version()
__all__ = ["core", "Binding", "Color", "Keymap", "PALETTE", "Status", "__version__"]
