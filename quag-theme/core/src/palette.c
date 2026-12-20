/* Palette, status, motion and size classes. */
#include "internal.h"

static const struct { const char *name; const char *hex; uint32_t rgb; } COLORS[QUAG_COLOR_COUNT] = {
    /* Water (backgrounds): deep pond, tinted blue, never pure black */
    {"BG", "#0E1620", 0x0E1620}, {"SURFACE", "#152230", 0x152230}, {"RAISED", "#1C2D3F", 0x1C2D3F},
    {"BORDER", "#2A3F55", 0x2A3F55},
    /* Ink (text) */
    {"TEXT", "#E4F3FB", 0xE4F3FB}, {"MUTED", "#93ADC2", 0x93ADC2}, {"FAINT", "#5F778D", 0x5F778D},
    /* Quagsire (brand) */
    {"QUAG", "#84D6F7", 0x84D6F7}, {"QUAG_HI", "#ADE7FF", 0xADE7FF}, {"BODY", "#639CBD", 0x639CBD},
    {"GILL", "#A897D6", 0xA897D6}, {"GILL_DEEP", "#6B5A8C", 0x6B5A8C}, {"NAVY", "#425284", 0x425284},
    /* Status */
    {"OK", "#7DD3A8", 0x7DD3A8}, {"WARN", "#F2C46D", 0xF2C46D}, {"ERR", "#F27D7F", 0xF27D7F},
};

static const struct { const char *name; const char *hex; uint32_t rgb; } LABELS[QUAG_LABEL_COUNT] = {
    {"blue", "#84D6F7", 0x84D6F7}, {"purple", "#A897D6", 0xA897D6}, {"green", "#7DD3A8", 0x7DD3A8},
    {"yellow", "#F2C46D", 0xF2C46D}, {"steel", "#639CBD", 0x639CBD}, {"pink", "#F28DB2", 0xF28DB2},
    {"teal", "#5FCFC4", 0x5FCFC4}, {"sand", "#D6A676", 0xD6A676},
};

static bool label_ok(int i) { return i >= 0 && i < QUAG_LABEL_COUNT; }
uint32_t quag_label_rgb(int i) { return label_ok(i) ? LABELS[i].rgb : 0; }
const char *quag_label_hex(int i) { return label_ok(i) ? LABELS[i].hex : ""; }
const char *quag_label_name(int i) { return label_ok(i) ? LABELS[i].name : ""; }

int quag_label_of(quag_str name) {
    for (int i = 0; i < QUAG_LABEL_COUNT; i++) {
        const char *n = LABELS[i].name;
        size_t k = 0;
        while (k < name.len && n[k]) {
            char c = name.ptr[k];
            if (c >= 'A' && c <= 'Z') c = (char)(c - 'A' + 'a');
            if (c != n[k]) break;
            k++;
        }
        if (k == name.len && !n[k]) return i;
    }
    return -1;
}

const char *quag_version(void) { return QUAG_VERSION; }

static bool valid(quag_color c) { return (unsigned)c < QUAG_COLOR_COUNT; }

uint32_t quag_rgb(quag_color c) { return valid(c) ? COLORS[c].rgb : 0; }
const char *quag_color_name(quag_color c) { return valid(c) ? COLORS[c].name : ""; }
const char *quag_color_hex(quag_color c) { return valid(c) ? COLORS[c].hex : ""; }

uint8_t quag_nearest_256(uint32_t rgb) {
    static const int STEPS[6] = { 0, 95, 135, 175, 215, 255 };
    int r = (int)(rgb >> 16 & 0xFF), g = (int)(rgb >> 8 & 0xFF), b = (int)(rgb & 0xFF);
    int ch[3] = { r, g, b }, idx[3];
    for (int k = 0; k < 3; k++) {
        int best = 0;
        for (int s = 1; s < 6; s++) {
            int d = STEPS[s] - ch[k], db = STEPS[best] - ch[k];
            if ((d < 0 ? -d : d) < (db < 0 ? -db : db)) best = s;
        }
        idx[k] = best;
    }
    int cube = 16 + 36 * idx[0] + 6 * idx[1] + idx[2];
    int avg = (r + g + b) / 3;
    int gi = (avg > 8 ? avg - 8 : 0) / 10;
    if (gi > 23) gi = 23;
    int gray = 8 + 10 * gi;
#define SQ(x) ((x) * (x))
    int d_gray = SQ(gray - r) + SQ(gray - g) + SQ(gray - b);
    int d_cube = SQ(STEPS[idx[0]] - r) + SQ(STEPS[idx[1]] - g) + SQ(STEPS[idx[2]] - b);
#undef SQ
    return (uint8_t)(d_gray < d_cube ? 232 + gi : cube);
}

const char *quag_status_icon(quag_status s) {
    switch (s) {
    case QUAG_STATUS_OK: return "\xE2\x9C\x93";   /* ✓ */
    case QUAG_STATUS_WARN: return "!";
    case QUAG_STATUS_ERR: return "\xE2\x9C\x97";  /* ✗ */
    case QUAG_STATUS_INFO: return "i";
    default: return "";
    }
}

quag_color quag_status_color(quag_status s) {
    switch (s) {
    case QUAG_STATUS_OK: return QUAG_COLOR_OK;
    case QUAG_STATUS_WARN: return QUAG_COLOR_WARN;
    case QUAG_STATUS_ERR: return QUAG_COLOR_ERR;
    case QUAG_STATUS_INFO: return QUAG_COLOR_BODY;
    default: return QUAG_COLOR_MUTED;
    }
}

uint64_t quag_ticks(uint64_t elapsed_ms) { return elapsed_ms / QUAG_TICK_MS; }
uint64_t quag_ticks_in(uint64_t ms) { return ms / QUAG_TICK_MS; }

const char *quag_spinner(uint64_t tick) {
    static const char *const FRAMES[QUAG_SPINNER_FRAMES] = {
        "\xE2\xA0\x8B", "\xE2\xA0\x99", "\xE2\xA0\xB9", "\xE2\xA0\xB8", "\xE2\xA0\xBC",
        "\xE2\xA0\xB4", "\xE2\xA0\xA6", "\xE2\xA0\xA7", "\xE2\xA0\x87", "\xE2\xA0\x8F",
    }; /* ⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏ */
    return FRAMES[tick % QUAG_SPINNER_FRAMES];
}

quag_size_class quag_size_class_of(uint32_t cols) {
    return cols >= QUAG_WIDE_COLS ? QUAG_WIDE : cols >= QUAG_MEDIUM_COLS ? QUAG_MEDIUM : QUAG_NARROW;
}
