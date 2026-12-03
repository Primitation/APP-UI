"""The home page through its keys, the way a user drives it (offscreen Qt)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.pages import Home  # noqa: E402
from quag.qt import ConfirmDialog, QuagWindow, application  # noqa: E402


def press(key) -> None:
    QTest.keyClick(QApplication.focusWidget(), key)
    QApplication.processEvents()


def test_keys_do_what_the_keymap_says():
    application([])
    win = QuagWindow(Home())
    win.show()
    QTest.qWaitForWindowExposed(win)
    page = win.page
    assert QApplication.focusWidget() is page.tasks.list
    press(Qt.Key.Key_Down)
    press(Qt.Key.Key_Space)
    assert page.items[1].done
    press(Qt.Key.Key_N)
    assert len(page.items) == 4
    press(Qt.Key.Key_Delete)
    dialog = next(o for o in win.findChildren(ConfirmDialog) if o.isVisible())
    press(Qt.Key.Key_Right)
    press(Qt.Key.Key_Return)  # Cancel → Delete
    assert len(page.items) == 3 and not dialog.isVisible()
    win.close()
