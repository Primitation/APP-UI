/* Runs core/cases.tsv against libquag, plus checks the shared file can't express (buffers, invalid UTF-8).
 * Usage: test_cases <path to cases.tsv>. Exit 1 on any failure. */
#include "quag.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXF 16
static int failures, checks;

static void fail(int line, const char *fn, const char *want, const char *got) {
    failures++;
    fprintf(stderr, "cases.tsv:%d %s: want [%s] got [%s]\n", line, fn, want, got);
}

static const char *arg(const char *s) { return strcmp(s, "\"\"") == 0 ? "" : s; }
static quag_str view(const char *s) { return quag_cstr(arg(s)); }
static double num(const char *s) { return strtod(s, NULL); }
static unsigned long long u(const char *s) { return strtoull(s, NULL, 10); }

static void expect(int line, const char *fn, const char *want, const char *got) {
    checks++;
    if (strcmp(arg(want), got) != 0) fail(line, fn, arg(want), got);
}

static void expect_num(int line, const char *fn, double want, double got) {
    checks++;
    if (!(fabs(want - got) <= 1e-9)) {
        char w[64], g[64];
        snprintf(w, sizeof w, "%.12g", want);
        snprintf(g, sizeof g, "%.12g", got);
        fail(line, fn, w, g);
    }
}

static const char *status_name(quag_status s) {
    static const char *N[] = { "none", "ok", "warn", "err", "info" };
    return (unsigned)s <= QUAG_STATUS_INFO ? N[s] : "?";
}
static const char *tf(bool b) { return b ? "true" : "false"; }

static quag_dir dir(const char *s) {
    return strcmp(s, "up") == 0 ? QUAG_UP : strcmp(s, "down") == 0 ? QUAG_DOWN : strcmp(s, "left") == 0 ? QUAG_LEFT : QUAG_RIGHT;
}

static quag_run run_kind(const char *s) {
    static const char *N[] = { "running", "starting", "stopping", "restarting", "stopped", "paused", "exited", "flapping" };
    for (int i = 0; i < 8; i++) if (strcmp(s, N[i]) == 0) return (quag_run)i;
    return QUAG_RUN_STOPPED;
}

/* "a|b|c" → numbers */
static size_t nums(const char *s, double *out, size_t max) {
    char buf[512];
    snprintf(buf, sizeof buf, "%s", s);
    size_t n = 0;
    for (char *t = strtok(buf, "|"); t && n < max; t = strtok(NULL, "|")) out[n++] = strtod(t, NULL);
    return n;
}

/* The keymap built by `binding` lines (strings live in this table). */
static char km_text[64][7][96];
static quag_binding km[64];
static size_t km_n;

static void join_indexes(char *out, size_t cap, const size_t *idx, size_t n) {
    out[0] = '\0';
    for (size_t i = 0; i < n; i++) {
        size_t l = strlen(out);
        snprintf(out + l, cap - l, "%s%zu", i ? "|" : "", idx[i]);
    }
}

/* A mask "0110" into bytes; its length. */
static size_t mask_in(uint8_t *out, const char *s) {
    s = arg(s);
    size_t n = 0;
    for (; s[n]; n++) out[n] = s[n] == '1';
    return n;
}
static void mask_out(char *out, const uint8_t *m, size_t n) {
    for (size_t i = 0; i < n; i++) out[i] = m[i] ? '1' : '0';
    out[n] = '\0';
}
static unsigned mods_of(const char *s) {
    return (strstr(s, "toggle") ? QUAG_SELECT_TOGGLE : 0) | (strstr(s, "range") ? QUAG_SELECT_RANGE : 0);
}

static void run(int line, char **f, int nf) {
    const char *fn = f[0];
    char got[512];
    if (!strcmp(fn, "width")) { snprintf(got, sizeof got, "%zu", quag_width(view(f[1]))); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "truncate")) {
        quag_str s = view(f[1]);
        bool ell;
        size_t keep = quag_truncate(s, (size_t)u(f[2]), &ell);
        snprintf(got, sizeof got, "%.*s%s", (int)keep, s.ptr, ell ? "\xE2\x80\xA6" : "");
        expect(line, fn, f[3], got);
    } else if (!strcmp(fn, "wrap")) {
        quag_str s = view(f[1]);
        quag_span lines[32];
        size_t n = quag_wrap(s, (size_t)u(f[2]), lines, 32);
        got[0] = '\0';
        for (size_t i = 0; i < n && i < 32; i++) {
            size_t l = strlen(got);
            snprintf(got + l, sizeof got - l, "%s%.*s", i ? "|" : "", (int)lines[i].len, s.ptr + lines[i].start);
        }
        expect(line, fn, f[3], got);
    } else if (!strcmp(fn, "contains_fold")) expect(line, fn, f[3], tf(quag_contains_fold(view(f[1]), view(f[2]))));
    else if (!strcmp(fn, "fmt_bytes")) { quag_fmt_bytes(got, sizeof got, u(f[1])); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "fmt_bytes_of")) { quag_fmt_bytes_of(got, sizeof got, u(f[1]), u(f[2])); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "fmt_age")) { quag_fmt_age(got, sizeof got, u(f[1])); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "fmt_uptime")) { quag_fmt_uptime(got, sizeof got, u(f[1])); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "fmt_num")) { quag_fmt_num(got, sizeof got, num(f[1]), view(f[2])); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "fmt_delta")) { quag_fmt_delta(got, sizeof got, num(f[1])); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "delta_status")) expect(line, fn, f[3], status_name(quag_delta_status(num(f[1]), !strcmp(f[2], "true"))));
    else if (!strcmp(fn, "freshness")) {
        quag_fmt_freshness(got, sizeof got, u(f[1]), u(f[2]));
        expect(line, fn, f[3], got);
        expect(line, fn, f[4], status_name(quag_freshness_status(u(f[1]), u(f[2]))));
    } else if (!strcmp(fn, "short_id")) {
        quag_str s = view(f[1]);
        quag_span sp = quag_short_id(s);
        snprintf(got, sizeof got, "%.*s", (int)sp.len, s.ptr + sp.start);
        expect(line, fn, f[2], got);
    } else if (!strcmp(fn, "secret")) { quag_fmt_secret(got, sizeof got, view(f[1])); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "run")) {
        quag_run k = run_kind(f[1]);
        int32_t n = (int32_t)strtol(f[2], NULL, 10);
        quag_fmt_run(got, sizeof got, k, n);
        expect(line, fn, f[3], got);
        expect(line, fn, f[4], status_name(quag_run_status(k, n)));
        expect(line, fn, f[5], tf(quag_run_busy(k)));
        expect(line, fn, f[6], tf(quag_run_up(k)));
    } else if (!strcmp(fn, "binding")) {
        size_t i = km_n++;
        for (int k = 0; k < 6; k++) snprintf(km_text[i][k], sizeof km_text[i][k], "%s", arg(f[k + 1]));
        km[i].key = quag_cstr(km_text[i][0]); km[i].what = quag_cstr(km_text[i][1]); km[i].group = quag_cstr(km_text[i][2]);
        km[i].hint = quag_cstr(km_text[i][3]); km[i].command = quag_cstr(km_text[i][4]); km[i].action = quag_cstr(km_text[i][5]);
        km[i].danger = !strcmp(f[7], "true");
    } else if (!strcmp(fn, "km_find")) { snprintf(got, sizeof got, "%td", quag_keymap_find(km, km_n, view(f[1]))); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "km_hints") || !strcmp(fn, "km_groups") || !strcmp(fn, "km_commands")) {
        size_t idx[64], n;
        const char *want = f[1];
        if (!strcmp(fn, "km_hints")) n = quag_keymap_hints(km, km_n, idx, 64);
        else if (!strcmp(fn, "km_groups")) n = quag_keymap_groups(km, km_n, idx, 64);
        else { n = quag_keymap_commands(km, km_n, view(f[1]), idx, 64); want = f[2]; }
        join_indexes(got, sizeof got, idx, n);
        expect(line, fn, want, got);
    } else if (!strcmp(fn, "key_matches")) expect(line, fn, f[3], tf(quag_key_matches(view(f[1]), view(f[2]))));
    else if (!strcmp(fn, "grid_move")) { snprintf(got, sizeof got, "%zu", quag_grid_move((size_t)u(f[1]), dir(f[2]), (size_t)u(f[3]), (size_t)u(f[4]))); expect(line, fn, f[5], got); }
    else if (!strcmp(fn, "grid_cols")) { snprintf(got, sizeof got, "%zu", quag_grid_cols((size_t)u(f[1]), (size_t)u(f[2]), (size_t)u(f[3]))); expect(line, fn, f[4], got); }
    else if (!strcmp(fn, "button_step")) { snprintf(got, sizeof got, "%zu", quag_button_step((size_t)u(f[1]), (size_t)u(f[2]), dir(f[3]))); expect(line, fn, f[4], got); }
    else if (!strcmp(fn, "button_press")) { snprintf(got, sizeof got, "%td", quag_button_press((size_t)u(f[1]), (size_t)u(f[2]))); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "progress_cells")) { snprintf(got, sizeof got, "%zu", quag_progress_cells(num(f[1]), (size_t)u(f[2]))); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "progress_halves")) { snprintf(got, sizeof got, "%zu", quag_progress_halves(num(f[1]), (size_t)u(f[2]))); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "progress_eighths")) { snprintf(got, sizeof got, "%zu", quag_progress_eighths(num(f[1]), (size_t)u(f[2]))); expect(line, fn, f[3], got); }
    else if (!strcmp(fn, "step_segments")) {
        quag_span seg[64];
        size_t n = quag_step_segments((size_t)u(f[1]), (size_t)u(f[2]), seg, 64);
        got[0] = '\0';
        for (size_t i = 0; i < n && i < 64; i++) {
            size_t l = strlen(got);
            snprintf(got + l, sizeof got - l, "%s%zu:%zu", i ? "|" : "", seg[i].start, seg[i].len);
        }
        expect(line, fn, f[3], got);
    } else if (!strcmp(fn, "step_halves")) { snprintf(got, sizeof got, "%zu", quag_step_halves((size_t)u(f[1]), (size_t)u(f[2]), num(f[3]), (size_t)u(f[4]))); expect(line, fn, f[5], got); }
    else if (!strcmp(fn, "usage_status")) expect(line, fn, f[2], status_name(quag_usage_status(num(f[1]))));
    else if (!strcmp(fn, "ticks")) { snprintf(got, sizeof got, "%llu", (unsigned long long)quag_ticks(u(f[1]))); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "ticks_in")) { snprintf(got, sizeof got, "%llu", (unsigned long long)quag_ticks_in(u(f[1]))); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "spinner")) expect(line, fn, f[2], quag_spinner(u(f[1])));
    else if (!strcmp(fn, "size_class")) {
        static const char *N[] = { "narrow", "medium", "wide" };
        expect(line, fn, f[2], N[quag_size_class_of((uint32_t)u(f[1]))]);
    } else if (!strcmp(fn, "label_hex")) expect(line, fn, f[2], quag_label_hex(atoi(f[1])));
    else if (!strcmp(fn, "label_name")) expect(line, fn, f[2], quag_label_name(atoi(f[1])));
    else if (!strcmp(fn, "label_of")) { snprintf(got, sizeof got, "%d", quag_label_of(view(f[1]))); expect(line, fn, f[2], got); }
    else if (!strcmp(fn, "nearest_256")) {
        snprintf(got, sizeof got, "%u", (unsigned)quag_nearest_256((uint32_t)strtoul(f[1] + 1, NULL, 16)));
        expect(line, fn, f[2], got);
    } else if (!strcmp(fn, "shares")) {
        double w[32], want[32], out[32];
        size_t n = nums(f[1], w, 32), m = nums(f[2], want, 32);
        quag_shares(w, out, n);
        checks++;
        if (n != m) fail(line, fn, f[2], "(different count)");
        for (size_t i = 0; i < n && i < m; i++) expect_num(line, fn, want[i], out[i]);
    } else if (!strcmp(fn, "ruler_step")) expect_num(line, fn, num(f[3]), quag_ruler_step(num(f[1]), num(f[2])));
    else if (!strcmp(fn, "nudge_point")) {
        /* "x:y|x:y" points */
        double xy[64], want[64], xr[2], yr[2];
        size_t n = 0, m = 0;
        char buf[512];
        snprintf(buf, sizeof buf, "%s", f[1]);
        for (char *t = strtok(buf, "|"); t && n < 32; t = strtok(NULL, "|")) { xy[2 * n] = strtod(t, &t); xy[2 * n + 1] = strtod(t + 1, NULL); n++; }
        snprintf(buf, sizeof buf, "%s", f[7]);
        for (char *t = strtok(buf, "|"); t && m < 32; t = strtok(NULL, "|")) { want[2 * m] = strtod(t, &t); want[2 * m + 1] = strtod(t + 1, NULL); m++; }
        char *e;
        xr[0] = strtod(f[5], &e); xr[1] = strtod(e + 1, NULL);
        yr[0] = strtod(f[6], &e); yr[1] = strtod(e + 1, NULL);
        quag_nudge_point(xy, n, (size_t)u(f[2]), num(f[3]), num(f[4]), xr, yr);
        for (size_t i = 0; i < 2 * n && i < 2 * m; i++) expect_num(line, fn, want[i], xy[i]);
    } else if (!strcmp(fn, "menu_place")) {
        double x, y;
        quag_menu_place(num(f[1]), num(f[2]), num(f[3]), num(f[4]), num(f[5]), num(f[6]), &x, &y);
        snprintf(got, sizeof got, "%g:%g", x, y); expect(line, fn, f[7], got);
    } else if (!strcmp(fn, "select_click")) {
        uint8_t m[64]; size_t n = mask_in(m, f[1]);
        size_t a = quag_select_click(m, n, (size_t)u(f[2]), (size_t)u(f[3]), mods_of(f[4]));
        mask_out(got, m, n); expect(line, fn, f[5], got);
        snprintf(got, sizeof got, "%zu", a); expect(line, fn, f[6], got);
    } else if (!strcmp(fn, "select_move")) {
        uint8_t m[64]; size_t n = mask_in(m, f[1]);
        size_t c = quag_select_move(m, n, (size_t)u(f[2]), (size_t)u(f[3]), (ptrdiff_t)strtoll(f[4], NULL, 10), !strcmp(f[5], "true"));
        mask_out(got, m, n); expect(line, fn, f[6], got);
        snprintf(got, sizeof got, "%zu", c); expect(line, fn, f[7], got);
    } else if (!strcmp(fn, "select_all")) {
        uint8_t m[64]; size_t n = mask_in(m, f[1]);
        quag_select_all(m, n); mask_out(got, m, n); expect(line, fn, f[2], got);
    } else if (!strcmp(fn, "pick_range") || !strcmp(fn, "pick_block") || !strcmp(fn, "pick_state")) {
        uint8_t m[64], p[64]; size_t n = mask_in(m, f[1]); mask_in(p, f[2]);
        size_t from = (size_t)u(f[3]), to = (size_t)u(f[4]);
        if (!strcmp(fn, "pick_state")) {
            static const char *names[] = {"none", "some", "all"};
            expect(line, fn, f[5], names[quag_pick_state(m, p, n, from, to)]);
        } else {
            if (!strcmp(fn, "pick_range")) quag_pick_range(m, p, n, from, to); else quag_pick_block(m, p, n, from, to);
            mask_out(got, m, n); expect(line, fn, f[5], got);
        }
    } else {
        failures++;
        fprintf(stderr, "cases.tsv:%d unknown function %s\n", line, fn);
    }
    (void)nf;
}

/* What the shared file can't express: small buffers, NULLs, invalid UTF-8, the palette table. */
static void direct(void) {
    char small[4];
    size_t need = quag_fmt_bytes(small, sizeof small, 431996928);
    checks++;
    if (need != 7 || strcmp(small, "412") != 0) fail(0, "fmt_bytes small buffer", "7 / 412", small);
    checks++;
    if (quag_fmt_age(NULL, 0, 12) != 7) fail(0, "fmt_age NULL buffer", "7", "?");
    char cut[6];
    quag_fmt_delta(cut, sizeof cut, 0.12); /* "▲ +12.0%": a cut never splits silently past the buffer */
    checks++;
    if (strlen(cut) != 5) fail(0, "fmt_delta cut", "5 bytes", cut);

    const char bad[] = { 'a', (char)0xFF, 'b', (char)0xE2, (char)0x94 }; /* a stray byte, then a cut-off ━ */
    quag_str s = { bad, sizeof bad };
    checks++;
    if (quag_width(s) != 4 || quag_chars(s) != 4) fail(0, "invalid UTF-8", "4 cells, 4 chars", "?");
    const char surrogate[] = { (char)0xED, (char)0xA0, (char)0x80, 'x' }; /* not allowed in UTF-8: 3 marks + x */
    quag_str s2 = { surrogate, sizeof surrogate };
    checks++;
    if (quag_chars(s2) != 4) fail(0, "surrogate bytes", "4 chars", "?");
    bool ell;
    checks++;
    if (quag_truncate(s, 2, &ell) != 1 || !ell) fail(0, "truncate invalid UTF-8", "keeps 1 byte + …", "?");
    checks++;
    if (quag_width(quag_cstr(NULL)) != 0) fail(0, "NULL string", "0", "?");

    for (int c = 0; c < QUAG_COLOR_COUNT; c++) {
        char hex[8];
        snprintf(hex, sizeof hex, "#%06X", (unsigned)quag_rgb((quag_color)c));
        expect(0, quag_color_name((quag_color)c), quag_color_hex((quag_color)c), hex);
    }
    checks++;
    if (quag_rgb(QUAG_COLOR_COUNT) != 0 || strcmp(quag_color_name((quag_color)99), "") != 0) fail(0, "color out of range", "0", "?");
    expect(0, "status icon", "\xE2\x9C\x93", quag_status_icon(QUAG_STATUS_OK));
    expect(0, "version", QUAG_VERSION, quag_version());
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: test_cases <cases.tsv>\n"); return 2; }
    FILE *fp = fopen(argv[1], "rb");
    if (!fp) { perror(argv[1]); return 2; }
    char buf[2048];
    int line = 0;
    while (fgets(buf, sizeof buf, fp)) {
        line++;
        buf[strcspn(buf, "\r\n")] = '\0';
        if (!buf[0] || buf[0] == '#') continue;
        char *f[MAXF];
        int nf = 0;
        for (char *p = buf; nf < MAXF;) {
            f[nf++] = p;
            char *t = strchr(p, '\t');
            if (!t) break;
            *t = '\0';
            p = t + 1;
        }
        for (int k = nf; k < MAXF; k++) f[k] = "";
        run(line, f, nf);
    }
    fclose(fp);
    direct();
    printf("libquag %s: %d checks, %d failed\n", quag_version(), checks, failures);
    return failures ? 1 : 0;
}
