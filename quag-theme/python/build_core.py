"""cffi build of `quag._core`: libquag's C sources compiled into the package.

Inside APP-UI the sources are ../core; they are copied to csrc/ first so the build (and an sdist) only
needs this folder.
"""
import shutil
import sys
from pathlib import Path

from cffi import FFI

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / "core"
CSRC = HERE / "csrc"

if (CORE / "include" / "quag.h").exists():
    if CSRC.exists():
        shutil.rmtree(CSRC)
    for part in ("include", "src"):
        shutil.copytree(CORE / part, CSRC / part)

CDEF = """
typedef struct quag_str { const char *ptr; size_t len; } quag_str;
typedef struct quag_span { size_t start; size_t len; } quag_span;
typedef int... quag_color;
typedef int... quag_status;
typedef int... quag_size_class;
typedef int... quag_run;
typedef int... quag_dir;
typedef struct quag_binding {
    quag_str key; quag_str what; quag_str group; quag_str hint; quag_str command; quag_str action; bool danger;
} quag_binding;

#define QUAG_TICK_MS ...
#define QUAG_SPINNER_FRAMES ...
#define QUAG_WIDE_COLS ...
#define QUAG_MEDIUM_COLS ...
#define QUAG_COLOR_COUNT ...
#define QUAG_STALE_AFTER_SECS ...
#define QUAG_EIGHTHS ...

const char *quag_version(void);
uint32_t quag_rgb(quag_color c);
const char *quag_color_name(quag_color c);
const char *quag_color_hex(quag_color c);
uint8_t quag_nearest_256(uint32_t rgb);
uint32_t quag_label_rgb(int i);
const char *quag_label_hex(int i);
const char *quag_label_name(int i);
int quag_label_of(quag_str name);
const char *quag_status_icon(quag_status s);
quag_color quag_status_color(quag_status s);
uint64_t quag_ticks(uint64_t elapsed_ms);
uint64_t quag_ticks_in(uint64_t ms);
const char *quag_spinner(uint64_t tick);
quag_size_class quag_size_class_of(uint32_t cols);

size_t quag_width(quag_str s);
size_t quag_chars(quag_str s);
size_t quag_truncate(quag_str s, size_t room, bool *ellipsis);
size_t quag_wrap(quag_str s, size_t width, quag_span *lines, size_t max);
bool quag_contains_fold(quag_str hay, quag_str needle);

size_t quag_fmt_bytes(char *out, size_t cap, uint64_t bytes);
size_t quag_fmt_bytes_of(char *out, size_t cap, uint64_t used, uint64_t limit);
size_t quag_fmt_age(char *out, size_t cap, uint64_t secs);
size_t quag_fmt_uptime(char *out, size_t cap, uint64_t secs);
size_t quag_fmt_num(char *out, size_t cap, double v, quag_str unit);
size_t quag_fmt_delta(char *out, size_t cap, double change);
quag_status quag_delta_status(double change, bool higher_is_better);
size_t quag_fmt_freshness(char *out, size_t cap, uint64_t age_secs, uint64_t stale_after);
quag_status quag_freshness_status(uint64_t age_secs, uint64_t stale_after);
quag_span quag_short_id(quag_str id);
size_t quag_fmt_secret(char *out, size_t cap, quag_str value);
size_t quag_fmt_run(char *out, size_t cap, quag_run kind, int32_t n);
quag_status quag_run_status(quag_run kind, int32_t n);
bool quag_run_busy(quag_run kind);
bool quag_run_up(quag_run kind);

bool quag_key_matches(quag_str binding_key, quag_str key);
ptrdiff_t quag_keymap_find(const quag_binding *km, size_t n, quag_str key);
size_t quag_keymap_hints(const quag_binding *km, size_t n, size_t *out, size_t max);
size_t quag_keymap_commands(const quag_binding *km, size_t n, quag_str query, size_t *out, size_t max);
size_t quag_keymap_groups(const quag_binding *km, size_t n, size_t *out, size_t max);

size_t quag_grid_move(size_t i, quag_dir d, size_t cols, size_t n);
size_t quag_grid_cols(size_t width, size_t tile, size_t gap);
size_t quag_button_step(size_t i, size_t n, quag_dir d);
ptrdiff_t quag_button_press(size_t i, size_t n);

size_t quag_select_click(uint8_t *sel, size_t n, size_t anchor, size_t i, unsigned mods);
size_t quag_select_move(uint8_t *sel, size_t n, size_t anchor, size_t cursor, ptrdiff_t delta, bool extend);
void quag_select_all(uint8_t *sel, size_t n);
void quag_pick_range(uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);
void quag_pick_block(uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);
int quag_pick_state(const uint8_t *picked, const uint8_t *pickable, size_t n, size_t from, size_t to);
void quag_menu_place(double x, double y, double w, double h, double screen_w, double screen_h, double *out_x, double *out_y);

size_t quag_progress_cells(double fraction, size_t width);
size_t quag_progress_halves(double fraction, size_t width);
size_t quag_progress_eighths(double fraction, size_t width);
size_t quag_step_segments(size_t total, size_t width, quag_span *out, size_t max);
size_t quag_step_halves(size_t i, size_t done, double current, size_t w);
quag_status quag_usage_status(double ratio);

void quag_shares(const double *weights, double *out, size_t n);
double quag_ruler_step(double span, double ticks);
void quag_nudge_point(double *xy, size_t n, size_t i, double dx, double dy, const double x_range[2], const double y_range[2]);
"""

ffibuilder = FFI()
ffibuilder.cdef(CDEF)
ffibuilder.set_source(
    "quag._core",
    '#include "quag.h"',
    sources=sorted(str(p.relative_to(HERE)) for p in (CSRC / "src").glob("*.c")),
    include_dirs=[str((CSRC / "include").relative_to(HERE)), str((CSRC / "src").relative_to(HERE))],
    extra_compile_args=["/utf-8"] if sys.platform == "win32" else ["-std=c11"],
    libraries=[] if sys.platform == "win32" else ["m"],
)

if __name__ == "__main__":
    ffibuilder.compile(verbose=True)
