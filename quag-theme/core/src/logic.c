/* Keymap rules, navigation, progress math, game-design helpers. */
#include "internal.h"

#include <math.h>
#include <string.h>

/* ───────────── keymap ───────────── */

static bool same(quag_str a, quag_str b) { return a.len == b.len && (a.len == 0 || memcmp(a.ptr, b.ptr, a.len) == 0); }

bool quag_key_matches(quag_str binding_key, quag_str key) {
    if (same(binding_key, key)) return true;
    size_t pos = 0;
    for (;;) {
        const char *sp = pos < binding_key.len ? memchr(binding_key.ptr + pos, ' ', binding_key.len - pos) : NULL;
        size_t end = sp ? (size_t)(sp - binding_key.ptr) : binding_key.len;
        quag_str alt = { binding_key.ptr + pos, end - pos };
        if (same(alt, key)) return true;
        if (!sp) return false;
        pos = end + 1;
    }
}

ptrdiff_t quag_keymap_find(const quag_binding *km, size_t n, quag_str key) {
    for (size_t i = 0; i < n; i++)
        if (quag_key_matches(km[i].key, key)) return (ptrdiff_t)i;
    return -1;
}

static void put_index(size_t *out, size_t max, size_t *count, size_t i) {
    if (*count < max) out[*count] = i;
    (*count)++;
}

size_t quag_keymap_hints(const quag_binding *km, size_t n, size_t *out, size_t max) {
    size_t count = 0;
    for (size_t i = 0; i < n; i++)
        if (km[i].hint.len) put_index(out, max, &count, i);
    return count;
}

size_t quag_keymap_commands(const quag_binding *km, size_t n, quag_str query, size_t *out, size_t max) {
    size_t count = 0;
    for (int danger = 0; danger <= 1; danger++)
        for (size_t i = 0; i < n; i++)
            if (km[i].command.len && km[i].danger == (bool)danger && quag_contains_fold(km[i].command, query))
                put_index(out, max, &count, i);
    return count;
}

size_t quag_keymap_groups(const quag_binding *km, size_t n, size_t *out, size_t max) {
    size_t count = 0;
    for (size_t i = 0; i < n; i++) {
        bool seen = false;
        for (size_t j = 0; j < i && !seen; j++) seen = same(km[j].group, km[i].group);
        if (!seen) put_index(out, max, &count, i);
    }
    return count;
}

/* ───────────── navigation ───────────── */

size_t quag_grid_move(size_t i, quag_dir d, size_t cols, size_t n) {
    if (n == 0) return 0;
    if (i > n - 1) i = n - 1;
    if (cols == 0) cols = 1;
    switch (d) {
    case QUAG_LEFT: return i > 0 ? i - 1 : 0;
    case QUAG_RIGHT: return i + 1 < n ? i + 1 : n - 1;
    case QUAG_UP: return i >= cols ? i - cols : i;
    case QUAG_DOWN:
        if (i + cols < n) return i + cols;
        return i / cols < (n - 1) / cols ? n - 1 : i;
    }
    return i;
}

size_t quag_grid_cols(size_t width, size_t tile, size_t gap) {
    size_t c = (width + gap) / (tile + gap > 0 ? tile + gap : 1);
    return c > 0 ? c : 1;
}

size_t quag_button_step(size_t i, size_t n, quag_dir d) {
    size_t last = n > 0 ? n - 1 : 0;
    if (i > last) i = last;
    if (d == QUAG_LEFT) return i > 0 ? i - 1 : 0;
    if (d == QUAG_RIGHT) return i + 1 < last ? i + 1 : last;
    return i;
}

ptrdiff_t quag_button_press(size_t i, size_t n) {
    if (n == 0) return -1;
    return (ptrdiff_t)(i < n ? i : n - 1);
}

/* ───────────── progress ───────────── */

static double clamp01(double f) { return f >= 0 ? (f <= 1 ? f : 1) : 0; } /* NaN → 0 */

static size_t scaled(double fraction, size_t width, size_t per_cell) {
    return (size_t)round(clamp01(fraction) * (double)width * (double)per_cell);
}

size_t quag_progress_cells(double fraction, size_t width) { return scaled(fraction, width, 1); }
size_t quag_progress_halves(double fraction, size_t width) { return scaled(fraction, width, 2); }
size_t quag_progress_eighths(double fraction, size_t width) { return scaled(fraction, width, QUAG_EIGHTHS); }

size_t quag_step_segments(size_t total, size_t width, quag_span *out, size_t max) {
    size_t n = total > 0 ? total : 1;
    size_t room = width > n - 1 ? width - (n - 1) : 0;
    for (size_t i = 0; i < n && i < max; i++) {
        size_t x0 = i * room / n, x1 = (i + 1) * room / n;
        out[i].start = x0 + i;
        out[i].len = x1 - x0;
    }
    return n;
}

size_t quag_step_halves(size_t i, size_t done, double current, size_t w) {
    if (i < done) return 2 * w;
    if (i == done) return scaled(current, w, 2);
    return 0;
}

quag_status quag_usage_status(double ratio) {
    if (ratio >= QUAG_USAGE_ERR) return QUAG_STATUS_ERR;
    if (ratio >= QUAG_USAGE_WARN) return QUAG_STATUS_WARN;
    return QUAG_STATUS_NONE;
}

/* ───────────── game design ───────────── */

void quag_shares(const double *weights, double *out, size_t n) {
    double total = 0;
    for (size_t i = 0; i < n; i++) total += weights[i];
    for (size_t i = 0; i < n; i++) out[i] = total > 0 ? weights[i] / total : 0;
}

double quag_ruler_step(double span, double ticks) {
    double raw = span / (ticks > 1 ? ticks : 1);
    if (!(raw > 0) || isinf(raw)) return 0;
    double p = pow(10, floor(log10(raw)));
    static const double M[4] = { 1, 2, 5, 10 };
    for (int k = 0; k < 4; k++)
        if (M[k] * p >= raw) return M[k] * p;
    return 10 * p;
}

static double clamp(double v, double lo, double hi) { return v < lo ? lo : v > hi ? hi : v; }

void quag_nudge_point(double *xy, size_t n, size_t i, double dx, double dy, const double x_range[2], const double y_range[2]) {
    if (i >= n) return;
    double lo = i == 0 ? x_range[0] : xy[2 * (i - 1)];
    double hi = i + 1 == n ? x_range[1] : xy[2 * (i + 1)];
    if (i != 0 && i + 1 != n) xy[2 * i] = clamp(xy[2 * i] + dx, lo, hi);
    xy[2 * i + 1] = clamp(xy[2 * i + 1] + dy, y_range[0], y_range[1]);
}
