/* Text: UTF-8, terminal width, truncate, wrap, case-folded search. */
#include "internal.h"

#include <string.h>

quag_str quag_cstr(const char *s) {
    quag_str r = { s ? s : "", s ? strlen(s) : 0 };
    return r;
}

uint32_t q_utf8_next(const char *s, size_t len, size_t *i) {
    /* Invalid input becomes U+FFFD, one per "maximal subpart" (as Rust and Python decode it): a cut-off
     * character counts once, a stray byte once. */
    const unsigned char *u = (const unsigned char *)s;
    size_t p = *i;
    unsigned char b = u[p];
    uint32_t c;
    size_t n;
    unsigned char lo = 0x80, hi = 0xBF; /* allowed range of the second byte */
    if (b < 0x80) { *i = p + 1; return b; }
    if (b >= 0xC2 && b <= 0xDF) { c = b & 0x1Fu; n = 1; }
    else if (b >= 0xE0 && b <= 0xEF) { c = b & 0x0Fu; n = 2; if (b == 0xE0) lo = 0xA0; if (b == 0xED) hi = 0x9F; }
    else if (b >= 0xF0 && b <= 0xF4) { c = b & 0x07u; n = 3; if (b == 0xF0) lo = 0x90; if (b == 0xF4) hi = 0x8F; }
    else { *i = p + 1; return 0xFFFD; }
    for (size_t k = 1; k <= n; k++) {
        unsigned char lo_k = k == 1 ? lo : 0x80, hi_k = k == 1 ? hi : 0xBF;
        if (p + k >= len || u[p + k] < lo_k || u[p + k] > hi_k) { *i = p + k; return 0xFFFD; }
        c = (c << 6) | (u[p + k] & 0x3Fu);
    }
    *i = p + 1 + n;
    return c;
}

typedef struct { uint32_t lo, hi; } range;

/* Zero width: combining marks, zero-width spaces and joiners, variation selectors. */
static const range ZERO[] = {
    {0x0300, 0x036F}, {0x0483, 0x0489}, {0x0591, 0x05BD}, {0x05BF, 0x05BF}, {0x05C1, 0x05C2}, {0x05C4, 0x05C5},
    {0x05C7, 0x05C7}, {0x0610, 0x061A}, {0x064B, 0x065F}, {0x0670, 0x0670}, {0x06D6, 0x06DC}, {0x06DF, 0x06E4},
    {0x06E7, 0x06E8}, {0x06EA, 0x06ED}, {0x0E31, 0x0E31}, {0x0E34, 0x0E3A}, {0x0E47, 0x0E4E}, {0x1AB0, 0x1AFF},
    {0x1DC0, 0x1DFF}, {0x200B, 0x200F}, {0x202A, 0x202E}, {0x2060, 0x2064}, {0x20D0, 0x20FF}, {0xFE00, 0xFE0F},
    {0xFE20, 0xFE2F}, {0xFEFF, 0xFEFF}, {0xE0100, 0xE01EF},
};

/* Two cells: East Asian Wide / Fullwidth, and emoji shown as pictures. */
static const range WIDE[] = {
    {0x1100, 0x115F}, {0x231A, 0x231B}, {0x2329, 0x232A}, {0x23E9, 0x23EC}, {0x23F0, 0x23F0}, {0x23F3, 0x23F3},
    {0x25FD, 0x25FE}, {0x2614, 0x2615}, {0x2648, 0x2653}, {0x267F, 0x267F}, {0x2693, 0x2693}, {0x26A1, 0x26A1},
    {0x26AA, 0x26AB}, {0x26BD, 0x26BE}, {0x26C4, 0x26C5}, {0x26CE, 0x26CE}, {0x26D4, 0x26D4}, {0x26EA, 0x26EA},
    {0x26F2, 0x26F3}, {0x26F5, 0x26F5}, {0x26FA, 0x26FA}, {0x26FD, 0x26FD}, {0x2705, 0x2705}, {0x270A, 0x270B},
    {0x2728, 0x2728}, {0x274C, 0x274C}, {0x274E, 0x274E}, {0x2753, 0x2755}, {0x2757, 0x2757}, {0x2795, 0x2797},
    {0x27B0, 0x27B0}, {0x27BF, 0x27BF}, {0x2B1B, 0x2B1C}, {0x2B50, 0x2B50}, {0x2B55, 0x2B55}, {0x2E80, 0x303E},
    {0x3041, 0x33FF}, {0x3400, 0x4DBF}, {0x4E00, 0x9FFF}, {0xA000, 0xA4CF}, {0xA960, 0xA97F}, {0xAC00, 0xD7A3},
    {0xF900, 0xFAFF}, {0xFE10, 0xFE19}, {0xFE30, 0xFE6F}, {0xFF00, 0xFF60}, {0xFFE0, 0xFFE6}, {0x16FE0, 0x16FE4},
    {0x17000, 0x18AFF}, {0x1B000, 0x1B2FF}, {0x1F004, 0x1F004}, {0x1F0CF, 0x1F0CF}, {0x1F18E, 0x1F18E},
    {0x1F191, 0x1F19A}, {0x1F200, 0x1F202}, {0x1F210, 0x1F23B}, {0x1F240, 0x1F248}, {0x1F250, 0x1F251},
    {0x1F260, 0x1F265}, {0x1F300, 0x1F320}, {0x1F32D, 0x1F335}, {0x1F337, 0x1F37C}, {0x1F37E, 0x1F393},
    {0x1F3A0, 0x1F3CA}, {0x1F3CF, 0x1F3D3}, {0x1F3E0, 0x1F3F0}, {0x1F3F4, 0x1F3F4}, {0x1F3F8, 0x1F43E},
    {0x1F440, 0x1F440}, {0x1F442, 0x1F4FC}, {0x1F4FF, 0x1F53D}, {0x1F54B, 0x1F54E}, {0x1F550, 0x1F567},
    {0x1F57A, 0x1F57A}, {0x1F595, 0x1F596}, {0x1F5A4, 0x1F5A4}, {0x1F5FB, 0x1F64F}, {0x1F680, 0x1F6C5},
    {0x1F6CC, 0x1F6CC}, {0x1F6D0, 0x1F6D2}, {0x1F6D5, 0x1F6D7}, {0x1F6EB, 0x1F6EC}, {0x1F6F4, 0x1F6FC},
    {0x1F7E0, 0x1F7EB}, {0x1F90C, 0x1F93A}, {0x1F93C, 0x1F945}, {0x1F947, 0x1F9FF}, {0x1FA70, 0x1FAFF},
    {0x20000, 0x2FFFD}, {0x30000, 0x3FFFD},
};

static bool in_ranges(uint32_t c, const range *r, size_t n) {
    size_t lo = 0, hi = n;
    while (lo < hi) {
        size_t mid = (lo + hi) / 2;
        if (c < r[mid].lo) hi = mid;
        else if (c > r[mid].hi) lo = mid + 1;
        else return true;
    }
    return false;
}

size_t q_char_width(uint32_t c) {
    if (c < 0x20 || (c >= 0x7F && c < 0xA0)) return 0; /* control characters */
    if (c < 0x300) return 1;
    if (in_ranges(c, ZERO, sizeof ZERO / sizeof ZERO[0])) return 0;
    if (in_ranges(c, WIDE, sizeof WIDE / sizeof WIDE[0])) return 2;
    return 1;
}

size_t quag_width(quag_str s) {
    size_t w = 0, i = 0;
    while (i < s.len) w += q_char_width(q_utf8_next(s.ptr, s.len, &i));
    return w;
}

size_t quag_chars(quag_str s) {
    size_t n = 0, i = 0;
    while (i < s.len) { q_utf8_next(s.ptr, s.len, &i); n++; }
    return n;
}

size_t quag_truncate(quag_str s, size_t room, bool *ellipsis) {
    if (quag_width(s) <= room) { if (ellipsis) *ellipsis = false; return s.len; }
    if (ellipsis) *ellipsis = room > 0;
    if (room == 0) return 0;
    /* keep characters while they and the "…" (1 cell) still fit */
    size_t w = 0, i = 0, kept = 0;
    while (i < s.len) {
        size_t cw = q_char_width(q_utf8_next(s.ptr, s.len, &i));
        if (w + cw + 1 > room) break;
        w += cw;
        kept = i;
    }
    return kept;
}

size_t quag_wrap(quag_str s, size_t width, quag_span *lines, size_t max) {
    size_t count = 0;
    size_t ls = 0, ll = 0, lw = 0; /* the line being built: start, bytes, cells */
    size_t pos = 0;
    for (;;) {
        const char *sp = pos < s.len ? memchr(s.ptr + pos, ' ', s.len - pos) : NULL;
        size_t end = sp ? (size_t)(sp - s.ptr) : s.len;
        quag_str word = { s.ptr + pos, end - pos };
        size_t ww = quag_width(word);
        if (ll > 0 && lw + 1 + ww > width) {
            if (count < max) { lines[count].start = ls; lines[count].len = ll; }
            count++;
            ll = 0; lw = 0;
        }
        if (ll > 0) { ll = end - ls; lw += 1 + ww; }
        else { ls = pos; ll = end - pos; lw = ww; }
        if (!sp) break;
        pos = end + 1;
    }
    if (count < max) { lines[count].start = ls; lines[count].len = ll; }
    return count + 1;
}

/* Lower case for ASCII and Latin-1 letters (À–Þ except ×). */
static uint32_t fold(uint32_t c) {
    if (c >= 'A' && c <= 'Z') return c + 32;
    if (c >= 0xC0 && c <= 0xDE && c != 0xD7) return c + 32;
    return c;
}

bool quag_contains_fold(quag_str hay, quag_str needle) {
    if (needle.len == 0) return true;
    size_t start = 0;
    while (start < hay.len) {
        size_t i = start, j = 0;
        while (i < hay.len && j < needle.len) {
            if (fold(q_utf8_next(hay.ptr, hay.len, &i)) != fold(q_utf8_next(needle.ptr, needle.len, &j))) break;
            if (j == needle.len) return true;
        }
        q_utf8_next(hay.ptr, hay.len, &start); /* next character */
    }
    return false;
}
