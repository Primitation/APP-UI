"""What the shared file can't say: the Python shapes of the core."""
from quag import PALETTE, Color, Keymap, Binding, Status, core, __version__
from pathlib import Path


def test_one_version():
    version = (Path(__file__).resolve().parents[3] / "VERSION").read_text().strip()
    assert __version__ == version == core.version()


def test_palette_and_status():
    assert PALETTE["QUAG"] == "#84D6F7" and Color.QUAG.rgb == 0x84D6F7
    assert len(PALETTE) == 16
    assert Status.OK.icon == "✓" and Status.ERR.color is Color.ERR and Status.INFO.color is Color.BODY


def test_keymap_views():
    km = Keymap([
        Binding("↑ ↓", "move", "Move", hint="move"),
        Binding("d", "delete (asks first)", "Act", hint="delete", command="Delete task", action="delete", danger=True),
        Binding("n", "new task", "Act", command="New task", action="new"),
    ])
    assert km.hints() == [("↑ ↓", "move"), ("d", "delete")]
    assert [b.command for b in km.commands()] == ["New task", "Delete task"]
    assert [g for g, _ in km.groups()] == ["Move", "Act"]
    assert km.find("↓").what == "move" and km.find("x") is None
    assert Keymap([]).find("x") is None and Keymap([]).hints() == []


def test_button_row_and_texts():
    row = core.ButtonRow([core.ActionButton("Mark done", "done", "primary"), core.ActionButton("Edit", "edit")])
    assert row.step(0, "→") == 1 and row.step(1, "→") == 1 and row.press(7) == "edit"
    long = "word " * 40
    assert len(core.wrap(long, 10)) > 16  # more lines than the first buffer holds
    assert core.fmt_num(3.14159, "x" * 100).endswith("x" * 100)  # more text than the first buffer holds
