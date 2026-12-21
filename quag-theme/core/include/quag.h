/*
 * libquag: the shared core of Quag (APP-UI). Everything that isn't drawing:
 * palette, motion, number and time formats, text width / truncate / wrap, keymap rules,
 * button rows, grids, progress math, status rules and the game-design helpers.
 *
 * Rust (quag-theme), Python (quag) and Unreal (QuagStyle) build on it. The Solid TypeScript
 * follows it, and every stack runs the same cases (core/cases.tsv), so they can't drift apart.
 *
 * C11. No allocation and no global state:
 *  - text goes IN as a view, `quag_str` (pointer + byte length, UTF-8, no NUL needed);
 *  - text comes OUT in a buffer the caller passes: `quag_fmt_*(out, cap, …)` returns the length
 *    the full text needs (without the NUL), like snprintf, and writes as much as fits, NUL-terminated;
 *  - parts of an input come back as `quag_span` (byte offset + byte length), not copies.
 */
#ifndef QUAG_H
#define QUAG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QUAG_VERSION "0.4.0"

/* How the functions are exported. A host that compiles the core into its own library sets it (the Unreal plugin
 * builds with QUAG_API=QUAGSTYLE_API, so other modules link to the plugin's copy). */
#ifndef QUAG_API
#  if defined(_WIN32) && defined(QUAG_SHARED)
#    ifdef QUAG_BUILDING
#      define QUAG_API __declspec(dllexport)
#    else
#      define QUAG_API __declspec(dllimport)
#    endif
#  elif defined(__GNUC__) && defined(QUAG_SHARED)
#    define QUAG_API __attribute__((visibility("default")))
#  else
#    define QUAG_API
#  endif
#endif

/* A UTF-8 text view: `len` bytes from `ptr` (no NUL needed). */
typedef struct quag_str { const char *ptr; size_t len; } quag_str;
/* A part of a text: byte offset and byte length. (Step segments reuse it as cell x and width.) */
typedef struct quag_span { size_t start; size_t len; } quag_span;

/* A view of a NUL-terminated string (NULL → empty). */
QUAG_API quag_str quag_cstr(const char *s);
/* "0.3.0" */
QUAG_API const char *quag_version(void);

/* ───────────── palette (DESIGN.md §2) ───────────── */

typedef enum quag_color {
    QUAG_COLOR_BG, QUAG_COLOR_SURFACE, QUAG_COLOR_RAISED, QUAG_COLOR_BORDER,
    QUAG_COLOR_TEXT, QUAG_COLOR_MUTED, QUAG_COLOR_FAINT,
    QUAG_COLOR_QUAG, QUAG_COLOR_QUAG_HI, QUAG_COLOR_BODY, QUAG_COLOR_GILL, QUAG_COLOR_GILL_DEEP, QUAG_COLOR_NAVY,
    QUAG_COLOR_OK, QUAG_COLOR_WARN, QUAG_COLOR_ERR,
    QUAG_COLOR_COUNT
} quag_color;

/* 0xRRGGBB (0 when out of range). */
QUAG_API uint32_t quag_rgb(quag_color c);
/* "QUAG_HI" ("" when out of range). */
QUAG_API const char *quag_color_name(quag_color c);
/* "#ADE7FF" ("" when out of range). */
QUAG_API const char *quag_color_hex(quag_color c);
/* The nearest xterm-256 color (16–255), for terminals without truecolor. */
QUAG_API uint8_t quag_nearest_256(uint32_t rgb);

/* ───────────── labels: colors people pick to mark their own things (DESIGN.md §2) ───────────── */

/* A repository, a project, a tag: blue purple green yellow steel pink teal sand (the chart series colors). A label
 * dot always sits next to a name; the color never carries meaning alone. */
#define QUAG_LABEL_COUNT 8

/* 0xRRGGBB of label `i` (0 when out of range). */
QUAG_API uint32_t quag_label_rgb(int i);
/* "#F28DB2" ("" when out of range). */
QUAG_API const char *quag_label_hex(int i);
/* "pink" ("" when out of range). */
QUAG_API const char *quag_label_name(int i);
/* The label with this name (any case), -1 when there is none: what an app saves is the name. */
QUAG_API int quag_label_of(quag_str name);

/* ───────────── status: only for real states, never decoration ───────────── */

typedef enum quag_status { QUAG_STATUS_NONE, QUAG_STATUS_OK, QUAG_STATUS_WARN, QUAG_STATUS_ERR, QUAG_STATUS_INFO } quag_status;

/* ✓ ! ✗ i ("" for none): meaning never relies on color alone. */
QUAG_API const char *quag_status_icon(quag_status s);
/* OK / WARN / ERR / BODY (info); MUTED for none. */
QUAG_API quag_color quag_status_color(quag_status s);

/* ───────────── motion: one clock for every animation ───────────── */

/* One tick = one spinner frame; 10 frames = one turn in 0.8 s (CSS --q-tick, --q-spin-turn). */
#define QUAG_TICK_MS 80
#define QUAG_SPINNER_FRAMES 10

/* Ticks after `elapsed_ms` of a clock (never count redraws). */
QUAG_API uint64_t quag_ticks(uint64_t elapsed_ms);
/* How many ticks `ms` lasts. */
QUAG_API uint64_t quag_ticks_in(uint64_t ms);
/* The braille spinner frame for `tick`. */
QUAG_API const char *quag_spinner(uint64_t tick);

/* ───────────── layout ───────────── */

#define QUAG_WIDE_COLS 120
#define QUAG_MEDIUM_COLS 80

typedef enum quag_size_class { QUAG_NARROW, QUAG_MEDIUM, QUAG_WIDE } quag_size_class;
/* Wide ≥ 120 columns, Medium ≥ 80, else Narrow (STRUCTURE.md §6). */
QUAG_API quag_size_class quag_size_class_of(uint32_t cols);

/* ───────────── text ───────────── */

/* Terminal cells the text takes (wide CJK / emoji = 2, combining marks = 0). */
QUAG_API size_t quag_width(quag_str s);
/* Unicode characters (scalar values). */
QUAG_API size_t quag_chars(quag_str s);
/* The overflow rule: how many bytes of `s` to keep so it fits in `room` cells, and whether to add "…" after
 * them. Fits → all of it, no "…". `room` 0 → nothing. */
QUAG_API size_t quag_truncate(quag_str s, size_t room, bool *ellipsis);
/* Word-wraps `s` (words split on single spaces) into lines of at most `width` cells; a word longer than the
 * width gets a line of its own. Writes up to `max` lines; returns how many there are (at least 1). */
QUAG_API size_t quag_wrap(quag_str s, size_t width, quag_span *lines, size_t max);
/* `needle` appears in `hay`, ignoring case (ASCII and Latin-1 letters: É = é). Empty needle → true. */
QUAG_API bool quag_contains_fold(quag_str hay, quag_str needle);

/* ───────────── formats (DESIGN.md "Numbers, units") ───────────── */

#define QUAG_BYTES_STEP 1024
#define QUAG_ONE_DECIMAL_BELOW 10
#define QUAG_NOW_SECS 5
#define QUAG_SHORT_ID_LEN 12
#define QUAG_SECRET_TAIL 4
#define QUAG_SECRET_MASK_MAX 12

/* `512 B`, `8.5 KiB`, `412 MiB`, `1.4 GiB` (binary units). */
QUAG_API size_t quag_fmt_bytes(char *out, size_t cap, uint64_t bytes);
/* `412 / 512 MiB`: used in the limit's unit. */
QUAG_API size_t quag_fmt_bytes_of(char *out, size_t cap, uint64_t used, uint64_t limit);
/* `now`, `12s ago`, `3m ago`, `2h ago`, `4d ago`. */
QUAG_API size_t quag_fmt_age(char *out, size_t cap, uint64_t secs);
/* `45s`, `12m`, `3h 20m`, `2d 4h`. */
QUAG_API size_t quag_fmt_uptime(char *out, size_t cap, uint64_t secs);
/* At most 3 significant digits after the point, trailing zeros dropped, then the unit: `0.25 s`, `12.5 ms`, `144 fps`. */
QUAG_API size_t quag_fmt_num(char *out, size_t cap, double v, quag_str unit);
/* `▲ +12.0%`, `▼ -3.5%`, `= 0%` (`change` is a fraction: 0.12 = 12 %). */
QUAG_API size_t quag_fmt_delta(char *out, size_t cap, double change);
/* OK when the change went the good way, ERR when not, NONE when there's no change. */
QUAG_API quag_status quag_delta_status(double change, bool higher_is_better);
/* `updated 3s ago`, or `stale 45s` once older than `stale_after`. */
QUAG_API size_t quag_fmt_freshness(char *out, size_t cap, uint64_t age_secs, uint64_t stale_after);
/* WARN when stale, else NONE. */
QUAG_API quag_status quag_freshness_status(uint64_t age_secs, uint64_t stale_after);
/* An id or digest shortened to 12 characters, `sha256:` dropped (a part of `id`). */
QUAG_API quag_span quag_short_id(quag_str id);
/* A secret masked: `••••••••3f9a` (at most 12 dots, the last 4 characters shown). */
QUAG_API size_t quag_fmt_secret(char *out, size_t cap, quag_str value);

/* ───────────── run state (containers, services, jobs) ───────────── */

#define QUAG_STALE_AFTER_SECS 30
#define QUAG_FLAPPING_RESTARTS 3

typedef enum quag_run {
    QUAG_RUN_RUNNING, QUAG_RUN_STARTING, QUAG_RUN_STOPPING, QUAG_RUN_RESTARTING,
    QUAG_RUN_STOPPED, QUAG_RUN_PAUSED,
    QUAG_RUN_EXITED,   /* `n` = exit code; 0 = finished fine */
    QUAG_RUN_FLAPPING  /* `n` = restarts in the window */
} quag_run;

/* `running`, `exited 0`, `crashed 137`, `restarted 5×`. */
QUAG_API size_t quag_fmt_run(char *out, size_t cap, quag_run kind, int32_t n);
/* Running → OK; busy or flapping → WARN; crashed → ERR; stopped / paused / exited 0 → NONE (not an error). */
QUAG_API quag_status quag_run_status(quag_run kind, int32_t n);
/* Starting, stopping or restarting (the icon animates). */
QUAG_API bool quag_run_busy(quag_run kind);
/* Running or flapping. */
QUAG_API bool quag_run_up(quag_run kind);

/* ───────────── keymap: the keys of a page, written once ───────────── */

/* One binding. Empty `hint` = not in the status bar; empty `command` = not in the command palette. */
typedef struct quag_binding {
    quag_str key;     /* what's displayed: "ctrl+k", "↑ ↓" (space-separated alternatives) */
    quag_str what;    /* the help text */
    quag_str group;   /* help section */
    quag_str hint;    /* short form for the status bar */
    quag_str command; /* name in the command palette */
    quag_str action;  /* the app's action id */
    bool danger;      /* destroys something: red in menus, listed last */
} quag_binding;

/* `key` is the binding's key or one of its space-separated alternatives. */
QUAG_API bool quag_key_matches(quag_str binding_key, quag_str key);
/* The first binding `key` matches, or -1. */
QUAG_API ptrdiff_t quag_keymap_find(const quag_binding *km, size_t n, quag_str key);
/* Indexes of the bindings with a hint, in order (status bar). Writes up to `max`; returns how many. */
QUAG_API size_t quag_keymap_hints(const quag_binding *km, size_t n, size_t *out, size_t max);
/* Indexes of the commands whose name contains `query` (ignoring case), danger ones last (palette). */
QUAG_API size_t quag_keymap_commands(const quag_binding *km, size_t n, quag_str query, size_t *out, size_t max);
/* Index of the first binding of each group, in first-seen order (help). */
QUAG_API size_t quag_keymap_groups(const quag_binding *km, size_t n, size_t *out, size_t max);

/* ───────────── navigation: grids and rows of buttons ───────────── */

typedef enum quag_dir { QUAG_UP, QUAG_DOWN, QUAG_LEFT, QUAG_RIGHT } quag_dir;

/* Where an arrow moves the selection in `n` tiles laid out in `cols` columns: ← → in reading order, ↑ ↓ a row,
 * ↓ above a short last row lands on the last tile. Never leaves the grid (n = 0 → 0). */
QUAG_API size_t quag_grid_move(size_t i, quag_dir d, size_t cols, size_t n);
/* Columns of `tile` cells (with `gap` between) that fit in `width` (at least 1). */
QUAG_API size_t quag_grid_cols(size_t width, size_t tile, size_t gap);
/* A row of `n` buttons: ← → move the focus, stopping at the ends (other directions keep it, clamped). */
QUAG_API size_t quag_button_step(size_t i, size_t n, quag_dir d);
/* The button Enter presses: the focused one, a stale index presses the last; -1 when there are none. */
QUAG_API ptrdiff_t quag_button_press(size_t i, size_t n);

/* ───────────── selection: several items of a list, lines of a diff ───────────── */

/* A selection over `n` items is one byte per item (0: not selected, else selected), kept by the caller, with an
 * anchor: where a Shift range starts. An anchor >= n means none. */
typedef enum quag_select_mods {
    QUAG_SELECT_PLAIN = 0,   /* a click: only this item */
    QUAG_SELECT_TOGGLE = 1,  /* Ctrl (Cmd on a Mac): this item in or out, the others stay */
    QUAG_SELECT_RANGE = 2,   /* Shift: from the anchor to here, instead of the rest (with TOGGLE: added to it) */
} quag_select_mods;
/* A click on item `i` with `mods` (QUAG_SELECT_* together). Returns the new anchor. */
QUAG_API size_t quag_select_click(uint8_t *sel, size_t n, size_t anchor, size_t i, unsigned mods);
/* ↑ ↓ from `cursor` by `delta` (clamped). Without `extend` only the new item is selected, and it is the new anchor
 * (set anchor = the result); with `extend` (Shift) the selection runs from `anchor`, which stays. Returns the new
 * cursor. */
QUAG_API size_t quag_select_move(uint8_t *sel, size_t n, size_t anchor, size_t cursor, ptrdiff_t delta, bool extend);
/* Ctrl A: every item. */
QUAG_API void quag_select_all(uint8_t *sel, size_t n);

/* Picking lines (a diff's changed lines, to take or leave): `pickable` says which lines can be picked. */
/* A click or a drag from line `from` to `to` (either order): every pickable line between them takes the opposite of
 * `from`'s state (when `from` can't be picked, the first pickable line of the range decides). A drag applies it to
 * the state it started from, each time the pointer moves. */
QUAG_API void quag_pick_range(uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);
/* A hunk's handle: its pickable lines (`from`..`to`, inclusive) all picked → none; else all. */
QUAG_API void quag_pick_block(uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);
/* How much of `from`..`to` is picked, for a checkbox: 0 none, 1 some, 2 all (no pickable line: 0). */
QUAG_API int quag_pick_state(const uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);

/* Where a menu opened at a point goes (right-click, or the Menu key under the item), in any unit (pixels, cells):
 * right of and below (x, y); flipped to the left of / above it when it doesn't fit; pushed inside the screen when
 * it fits neither way. Writes the menu's top-left corner. */
QUAG_API void quag_menu_place(double x, double y, double w, double h, double screen_w, double screen_h, double *out_x, double *out_y);

/* ───────────── progress and meters ───────────── */

#define QUAG_EIGHTHS 8
#define QUAG_USAGE_WARN 0.8
#define QUAG_USAGE_ERR 1.0

/* Filled cells / half cells / eighths of a cell for `fraction` (clamped to 0–1) of a bar `width` cells wide. */
QUAG_API size_t quag_progress_cells(double fraction, size_t width);
QUAG_API size_t quag_progress_halves(double fraction, size_t width);
QUAG_API size_t quag_progress_eighths(double fraction, size_t width);
/* Stepped progress: each step's cells (x in .start, width in .len) in a bar `width` wide, 1 cell between
 * steps. Writes up to `max`; returns how many steps there are (at least 1). */
QUAG_API size_t quag_step_segments(size_t total, size_t width, quag_span *out, size_t max);
/* Filled half cells of step `i` (`w` cells wide): done steps full, the current one by `current` (0–1), later ones 0. */
QUAG_API size_t quag_step_halves(size_t i, size_t done, double current, size_t w);
/* Usage of a limit: WARN from 80 %, ERR at or over 100 %, else NONE. */
QUAG_API quag_status quag_usage_status(double ratio);

/* ───────────── game design helpers ───────────── */

/* Each weight's share of the total (0–1); all zero → all zero. `out` may be `weights`. */
QUAG_API void quag_shares(const double *weights, double *out, size_t n);
/* A "nice" ruler step (1, 2, 5 × 10ⁿ) for `span` shown with about `ticks` labels (0 for an empty span). */
QUAG_API double quag_ruler_step(double span, double ticks);
/* Moves key `i` of a curve (`xy` = n pairs x, y, sorted by x) by (dx, dy): it stays between its neighbours on x
 * and inside the ranges; the first and last keys keep their x. */
QUAG_API void quag_nudge_point(double *xy, size_t n, size_t i, double dx, double dy, const double x_range[2], const double y_range[2]);

#ifdef __cplusplus
}
#endif

#endif /* QUAG_H */
