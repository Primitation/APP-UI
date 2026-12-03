/* Output buffers and the one decimal formatter every stack agrees with. */
#include "internal.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

qw qw_new(char *out, size_t cap) {
    qw w = { out, cap, 0 };
    if (out && cap) out[0] = '\0';
    return w;
}

void qw_put(qw *w, const char *s, size_t n) {
    if (w->out && w->cap && w->len < w->cap - 1) {
        size_t room = w->cap - 1 - w->len;
        memcpy(w->out + w->len, s, n < room ? n : room);
    }
    w->len += n;
}

void qw_cstr(qw *w, const char *s) { qw_put(w, s, strlen(s)); }

void qw_u64(qw *w, uint64_t v) {
    char buf[24];
    size_t i = sizeof buf;
    do { buf[--i] = (char)('0' + v % 10); v /= 10; } while (v);
    qw_put(w, buf + i, sizeof buf - i);
}

void qw_i64(qw *w, int64_t v) {
    if (v < 0) { qw_put(w, "-", 1); qw_u64(w, (uint64_t)0 - (uint64_t)v); }
    else qw_u64(w, (uint64_t)v);
}

size_t qw_end(qw *w) {
    if (w->out && w->cap) w->out[w->len < w->cap ? w->len : w->cap - 1] = '\0';
    return w->len;
}

/* Exact digits first (printf of a double is exact on glibc and the Windows UCRT), then round the digit string
 * half away from zero ourselves: printf's own rounding of exact ties differs between platforms. 40 extra
 * digits are far below the distance from any double we format to a rounding tie that isn't exact. */
static size_t fixed_digits(char *dst, size_t cap, double a, int d) {
    char tmp[512];
    int n = snprintf(tmp, sizeof tmp, "%.*f", d + 40, a);
    if (n < 0 || (size_t)n >= sizeof tmp) { dst[0] = '\0'; return 0; }
    char *dot = strchr(tmp, '.');
    size_t ilen = (size_t)(dot - tmp);
    /* digits = integer part + first d decimals; round on decimal d+1 */
    char digits[512];
    size_t k = 0;
    memcpy(digits, tmp, ilen); k = ilen;
    memcpy(digits + k, dot + 1, (size_t)d); k += (size_t)d;
    bool up = dot[1 + d] >= '5';
    size_t lead = 0;
    if (up) {
        size_t j = k;
        while (j > 0) {
            if (digits[j - 1] == '9') { digits[j - 1] = '0'; j--; }
            else { digits[j - 1]++; break; }
        }
        if (j == 0) lead = 1; /* 9.99 → 10.00 */
    }
    size_t out = 0;
    size_t int_len = ilen + lead;
    if (out + int_len + (size_t)d + 2 > cap) { dst[0] = '\0'; return 0; }
    if (lead) dst[out++] = '1';
    memcpy(dst + out, digits, ilen); out += ilen;
    if (d > 0) { dst[out++] = '.'; memcpy(dst + out, digits + ilen, (size_t)d); out += (size_t)d; }
    dst[out] = '\0';
    return out;
}

void qw_fixed(qw *w, double v, int d, bool plus_sign) {
    if (isnan(v)) { qw_cstr(w, "NaN"); return; }
    if (isinf(v)) { qw_cstr(w, v < 0 ? "-inf" : (plus_sign ? "+inf" : "inf")); return; }
    if (d < 0) d = 0;
    if (d > 20) d = 20;
    char buf[512];
    size_t n = fixed_digits(buf, sizeof buf, fabs(v), d);
    if (v < 0) qw_put(w, "-", 1);
    else if (plus_sign) qw_put(w, "+", 1);
    qw_put(w, buf, n);
}

void qw_fixed_trim(qw *w, double v, int d) {
    char buf[600];
    qw t = qw_new(buf, sizeof buf);
    qw_fixed(&t, v, d, false);
    size_t n = qw_end(&t);
    if (n >= sizeof buf) n = sizeof buf - 1;
    if (memchr(buf, '.', n)) {
        while (n > 0 && buf[n - 1] == '0') n--;
        if (n > 0 && buf[n - 1] == '.') n--;
    }
    qw_put(w, buf, n);
}
