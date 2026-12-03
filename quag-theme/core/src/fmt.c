/* Formats: bytes, ages, numbers, deltas, freshness, ids, secrets, run states. */
#include "internal.h"

#include <math.h>
#include <string.h>

static const char *const UNITS[] = { "B", "KiB", "MiB", "GiB", "TiB" };
#define UNIT_COUNT (sizeof UNITS / sizeof UNITS[0])
#define MINUTE 60u
#define HOUR (60u * MINUTE)
#define DAY (24u * HOUR)

/* The unit index and value of `b` in that unit. */
static size_t unit_of(uint64_t b, double *v) {
    size_t i = 0;
    *v = (double)b;
    while (*v >= QUAG_BYTES_STEP && i < UNIT_COUNT - 1) { *v /= QUAG_BYTES_STEP; i++; }
    return i;
}

/* `v` the house way for bytes: one decimal below 10, none above. */
static void bytes_value(qw *w, double v, size_t unit) {
    if (unit > 0 && v < QUAG_ONE_DECIMAL_BELOW) qw_fixed_trim(w, v, 1);
    else qw_fixed(w, v, 0, false);
}

size_t quag_fmt_bytes(char *out, size_t cap, uint64_t bytes) {
    qw w = qw_new(out, cap);
    double v;
    size_t i = unit_of(bytes, &v);
    if (i == 0) qw_u64(&w, bytes);
    else bytes_value(&w, v, i);
    qw_put(&w, " ", 1);
    qw_cstr(&w, UNITS[i]);
    return qw_end(&w);
}

size_t quag_fmt_bytes_of(char *out, size_t cap, uint64_t used, uint64_t limit) {
    qw w = qw_new(out, cap);
    double lv;
    size_t i = unit_of(limit, &lv);
    double u = (double)used / pow(QUAG_BYTES_STEP, (double)i);
    bytes_value(&w, u, i);
    qw_put(&w, " / ", 3);
    if (i == 0) qw_u64(&w, limit);
    else bytes_value(&w, lv, i);
    qw_put(&w, " ", 1);
    qw_cstr(&w, UNITS[i]);
    return qw_end(&w);
}

size_t quag_fmt_age(char *out, size_t cap, uint64_t s) {
    qw w = qw_new(out, cap);
    if (s < QUAG_NOW_SECS) qw_cstr(&w, "now");
    else if (s < MINUTE) { qw_u64(&w, s); qw_cstr(&w, "s ago"); }
    else if (s < HOUR) { qw_u64(&w, s / MINUTE); qw_cstr(&w, "m ago"); }
    else if (s < DAY) { qw_u64(&w, s / HOUR); qw_cstr(&w, "h ago"); }
    else { qw_u64(&w, s / DAY); qw_cstr(&w, "d ago"); }
    return qw_end(&w);
}

size_t quag_fmt_uptime(char *out, size_t cap, uint64_t s) {
    qw w = qw_new(out, cap);
    if (s < MINUTE) { qw_u64(&w, s); qw_put(&w, "s", 1); }
    else if (s < HOUR) { qw_u64(&w, s / MINUTE); qw_put(&w, "m", 1); }
    else if (s < DAY) { qw_u64(&w, s / HOUR); qw_put(&w, "h ", 2); qw_u64(&w, s % HOUR / MINUTE); qw_put(&w, "m", 1); }
    else { qw_u64(&w, s / DAY); qw_put(&w, "d ", 2); qw_u64(&w, s % DAY / HOUR); qw_put(&w, "h", 1); }
    return qw_end(&w);
}

size_t quag_fmt_num(char *out, size_t cap, double v, quag_str unit) {
    qw w = qw_new(out, cap);
    double a = fabs(v);
    qw_fixed_trim(&w, v, a >= 100 ? 0 : a >= 10 ? 1 : 2);
    if (unit.len) { qw_put(&w, " ", 1); qw_put(&w, unit.ptr, unit.len); }
    return qw_end(&w);
}

static bool no_change(double change) { return !(fabs(change) >= 0.0005); }

size_t quag_fmt_delta(char *out, size_t cap, double change) {
    qw w = qw_new(out, cap);
    if (no_change(change)) qw_cstr(&w, "= 0%");
    else {
        qw_cstr(&w, change > 0 ? "\xE2\x96\xB2 " : "\xE2\x96\xBC "); /* ▲ ▼ */
        qw_fixed(&w, change * 100, 1, true);
        qw_put(&w, "%", 1);
    }
    return qw_end(&w);
}

quag_status quag_delta_status(double change, bool higher_is_better) {
    if (no_change(change)) return QUAG_STATUS_NONE;
    return (change > 0) == higher_is_better ? QUAG_STATUS_OK : QUAG_STATUS_ERR;
}

size_t quag_fmt_freshness(char *out, size_t cap, uint64_t age_secs, uint64_t stale_after) {
    qw w = qw_new(out, cap);
    if (age_secs > stale_after) { qw_cstr(&w, "stale "); qw_u64(&w, age_secs); qw_put(&w, "s", 1); }
    else {
        char a[32];
        quag_fmt_age(a, sizeof a, age_secs);
        qw_cstr(&w, "updated ");
        qw_cstr(&w, a);
    }
    return qw_end(&w);
}

quag_status quag_freshness_status(uint64_t age_secs, uint64_t stale_after) {
    return age_secs > stale_after ? QUAG_STATUS_WARN : QUAG_STATUS_NONE;
}

quag_span quag_short_id(quag_str id) {
    static const char PREFIX[] = "sha256:";
    size_t start = 0;
    if (id.len >= sizeof PREFIX - 1 && memcmp(id.ptr, PREFIX, sizeof PREFIX - 1) == 0) start = sizeof PREFIX - 1;
    size_t i = start, n = 0;
    while (i < id.len && n < QUAG_SHORT_ID_LEN) { q_utf8_next(id.ptr, id.len, &i); n++; }
    quag_span r = { start, i - start };
    return r;
}

size_t quag_fmt_secret(char *out, size_t cap, quag_str value) {
    qw w = qw_new(out, cap);
    size_t n = quag_chars(value);
    size_t hidden = n > QUAG_SECRET_TAIL ? n - QUAG_SECRET_TAIL : 0;
    size_t dots = hidden < QUAG_SECRET_MASK_MAX ? hidden : QUAG_SECRET_MASK_MAX;
    for (size_t k = 0; k < dots; k++) qw_put(&w, "\xE2\x80\xA2", 3); /* • */
    size_t i = 0;
    for (size_t k = 0; k < hidden; k++) q_utf8_next(value.ptr, value.len, &i);
    qw_put(&w, value.ptr + i, value.len - i);
    return qw_end(&w);
}

size_t quag_fmt_run(char *out, size_t cap, quag_run kind, int32_t n) {
    qw w = qw_new(out, cap);
    switch (kind) {
    case QUAG_RUN_RUNNING: qw_cstr(&w, "running"); break;
    case QUAG_RUN_STARTING: qw_cstr(&w, "starting"); break;
    case QUAG_RUN_STOPPING: qw_cstr(&w, "stopping"); break;
    case QUAG_RUN_RESTARTING: qw_cstr(&w, "restarting"); break;
    case QUAG_RUN_STOPPED: qw_cstr(&w, "stopped"); break;
    case QUAG_RUN_PAUSED: qw_cstr(&w, "paused"); break;
    case QUAG_RUN_EXITED:
        qw_cstr(&w, n == 0 ? "exited " : "crashed ");
        qw_i64(&w, n);
        break;
    case QUAG_RUN_FLAPPING:
        qw_cstr(&w, "restarted ");
        qw_i64(&w, n);
        qw_cstr(&w, "\xC3\x97"); /* × */
        break;
    }
    return qw_end(&w);
}

quag_status quag_run_status(quag_run kind, int32_t n) {
    switch (kind) {
    case QUAG_RUN_RUNNING: return QUAG_STATUS_OK;
    case QUAG_RUN_STARTING: case QUAG_RUN_STOPPING: case QUAG_RUN_RESTARTING: case QUAG_RUN_FLAPPING: return QUAG_STATUS_WARN;
    case QUAG_RUN_EXITED: return n != 0 ? QUAG_STATUS_ERR : QUAG_STATUS_NONE;
    default: return QUAG_STATUS_NONE;
    }
}

bool quag_run_busy(quag_run kind) {
    return kind == QUAG_RUN_STARTING || kind == QUAG_RUN_STOPPING || kind == QUAG_RUN_RESTARTING;
}

bool quag_run_up(quag_run kind) { return kind == QUAG_RUN_RUNNING || kind == QUAG_RUN_FLAPPING; }
