"""The home page through its keys, the way a user drives it (Textual's test pilot)."""
import asyncio

from app.__main__ import App
from app.pages import Home
from quag.tui import ConfirmDialog


async def until(pilot, ready, timeout: float = 5.0) -> None:
    waited = 0.0
    while not ready():
        assert waited < timeout, "timed out"
        await pilot.pause(0.02)
        waited += 0.02


def test_keys_do_what_the_keymap_says():
    async def main():
        app = App()
        async with app.run_test(size=(90, 24)) as pilot:
            await until(pilot, lambda: isinstance(app.screen, Home) and app.focused is not None)
            page = app.screen
            await pilot.press("down", "space")
            await until(pilot, lambda: page.items[1].done)
            await pilot.press("n")
            await until(pilot, lambda: len(page.items) == 4)
            await pilot.press("delete")
            await until(pilot, lambda: isinstance(app.screen, ConfirmDialog))
            await pilot.press("right", "enter")  # Cancel → Delete
            await until(pilot, lambda: len(page.items) == 3 and isinstance(app.screen, Home))
            await pilot.press("q")
    asyncio.run(main())
