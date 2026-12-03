"""Sizes of the Qt parts, in pixels (DESIGN.md §8: the same scale as the desktop CSS, `--q-space-1…6`)."""

#: --q-space-1…6
SPACE = (0, 4, 8, 12, 16, 24, 32)
#: corners: tags / kbd, buttons / inputs, cards / dialogs
RADIUS_SM, RADIUS, RADIUS_LG = 4, 6, 10
#: text: body, small (status bar, table headers, section labels), kbd, dialog title, page title
TEXT_PX, SMALL_PX, KBD_PX, DIALOG_TITLE_PX, PAGE_TITLE_PX = 14, 12, 11, 16, 20
BUTTON_H, INPUT_H = 32, 34
PROGRESS_H = 6
SELECTED_BAR = 3
FOCUS_RING = 2
DIALOG_W, PALETTE_W = 420, 560
#: the command palette sits this far down the window (14vh)
PALETTE_TOP = 0.14
PALETTE_ROWS = 10
SPINNER_PX, SPINNER_PEN = 14, 2
TOAST_MS = 3000
#: the 12 % Quag tint (--q-quag-soft): selected nav, hover on a secondary button
SOFT_ALPHA = 0x1F
#: the dim behind dialogs
BACKDROP_ALPHA = 0.6
#: a danger button's hover tint (#F27D7F22)
DANGER_HOVER_ALPHA = 0x22
FONT = ("Inter", "Instrument Sans", "Segoe UI", "Cantarell", "sans-serif")
MONO = ("JetBrains Mono", "Cascadia Code", "Consolas", "monospace")
