"""Glyphs the parts draw with (the same as the Rust `consts::glyph`)."""

#: Horizontal eighths, empty to full (smooth progress).
EIGHTHS_RIGHT = ("", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█")
#: Thin line: full cell, half cell, track (stepped progress, meters).
LINE_FULL, LINE_HALF, LINE_TRACK = "━", "╸", "─"
#: A button with keyboard focus; a selected row; the app title.
FOCUS_MARK, ROW_MARK, APP_MARK = "▸", "▌", "◆"
#: Between key hints.
SEP = "·"
