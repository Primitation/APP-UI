//! CORE: the shared logic of Quag, from libquag (`core/`, C). Everything that isn't drawing: formats, text
//! width / truncate / wrap, keymap rules, grids, button rows, progress math, status rules, game helpers.
//! The parts of this crate call these, and Python and Unreal call the same C, so every stack behaves alike
//! (checked by the shared cases in `core/cases.tsv`). Safe wrappers: no `unsafe` leaves this module.

use crate::Status;
use std::ffi::{c_char, CStr};

#[allow(non_camel_case_types)]
mod ffi {
    use std::ffi::c_char;

    #[repr(C)]
    #[derive(Clone, Copy)]
    pub struct quag_str { pub ptr: *const c_char, pub len: usize }
    #[repr(C)]
    #[derive(Clone, Copy, Default)]
    pub struct quag_span { pub start: usize, pub len: usize }
    #[repr(C)]
    #[derive(Clone, Copy)]
    pub struct quag_binding {
        pub key: quag_str, pub what: quag_str, pub group: quag_str, pub hint: quag_str,
        pub command: quag_str, pub action: quag_str, pub danger: bool,
    }

    // enums are C ints: passed and returned as i32
    unsafe extern "C" {
        pub fn quag_version() -> *const c_char;
        pub fn quag_rgb(c: i32) -> u32;
        pub fn quag_nearest_256(rgb: u32) -> u8;
        pub fn quag_label_rgb(i: i32) -> u32;
        pub fn quag_label_hex(i: i32) -> *const c_char;
        pub fn quag_label_name(i: i32) -> *const c_char;
        pub fn quag_label_of(name: quag_str) -> i32;
        pub fn quag_status_icon(s: i32) -> *const c_char;
        pub fn quag_ticks(elapsed_ms: u64) -> u64;
        pub fn quag_ticks_in(ms: u64) -> u64;
        pub fn quag_spinner(tick: u64) -> *const c_char;
        pub fn quag_size_class_of(cols: u32) -> i32;

        pub fn quag_width(s: quag_str) -> usize;
        pub fn quag_chars(s: quag_str) -> usize;
        pub fn quag_truncate(s: quag_str, room: usize, ellipsis: *mut bool) -> usize;
        pub fn quag_wrap(s: quag_str, width: usize, lines: *mut quag_span, max: usize) -> usize;
        pub fn quag_contains_fold(hay: quag_str, needle: quag_str) -> bool;

        pub fn quag_fmt_bytes(out: *mut c_char, cap: usize, bytes: u64) -> usize;
        pub fn quag_fmt_bytes_of(out: *mut c_char, cap: usize, used: u64, limit: u64) -> usize;
        pub fn quag_fmt_age(out: *mut c_char, cap: usize, secs: u64) -> usize;
        pub fn quag_fmt_uptime(out: *mut c_char, cap: usize, secs: u64) -> usize;
        pub fn quag_fmt_num(out: *mut c_char, cap: usize, v: f64, unit: quag_str) -> usize;
        pub fn quag_fmt_delta(out: *mut c_char, cap: usize, change: f64) -> usize;
        pub fn quag_delta_status(change: f64, higher_is_better: bool) -> i32;
        pub fn quag_fmt_freshness(out: *mut c_char, cap: usize, age: u64, stale_after: u64) -> usize;
        pub fn quag_freshness_status(age: u64, stale_after: u64) -> i32;
        pub fn quag_short_id(id: quag_str) -> quag_span;
        pub fn quag_fmt_secret(out: *mut c_char, cap: usize, value: quag_str) -> usize;
        pub fn quag_fmt_run(out: *mut c_char, cap: usize, kind: i32, n: i32) -> usize;
        pub fn quag_run_status(kind: i32, n: i32) -> i32;
        pub fn quag_run_busy(kind: i32) -> bool;
        pub fn quag_run_up(kind: i32) -> bool;

        pub fn quag_key_matches(binding_key: quag_str, key: quag_str) -> bool;
        pub fn quag_keymap_find(km: *const quag_binding, n: usize, key: quag_str) -> isize;
        pub fn quag_keymap_hints(km: *const quag_binding, n: usize, out: *mut usize, max: usize) -> usize;
        pub fn quag_keymap_commands(km: *const quag_binding, n: usize, query: quag_str, out: *mut usize, max: usize) -> usize;
        pub fn quag_keymap_groups(km: *const quag_binding, n: usize, out: *mut usize, max: usize) -> usize;

        pub fn quag_grid_move(i: usize, d: i32, cols: usize, n: usize) -> usize;
        pub fn quag_select_click(sel: *mut u8, n: usize, anchor: usize, i: usize, mods: u32) -> usize;
        pub fn quag_select_move(sel: *mut u8, n: usize, anchor: usize, cursor: usize, delta: isize, extend: bool) -> usize;
        pub fn quag_select_all(sel: *mut u8, n: usize);
        pub fn quag_menu_place(x: f64, y: f64, w: f64, h: f64, screen_w: f64, screen_h: f64, out_x: *mut f64, out_y: *mut f64);
        pub fn quag_pick_range(picked: *mut u8, pickable: *const u8, n: usize, from: usize, to: usize);
        pub fn quag_pick_block(picked: *mut u8, pickable: *const u8, n: usize, from: usize, to: usize);
        pub fn quag_pick_state(picked: *const u8, pickable: *const u8, n: usize, from: usize, to: usize) -> i32;
        pub fn quag_grid_cols(width: usize, tile: usize, gap: usize) -> usize;
        pub fn quag_button_step(i: usize, n: usize, d: i32) -> usize;
        pub fn quag_button_press(i: usize, n: usize) -> isize;

        pub fn quag_progress_cells(fraction: f64, width: usize) -> usize;
        pub fn quag_progress_halves(fraction: f64, width: usize) -> usize;
        pub fn quag_progress_eighths(fraction: f64, width: usize) -> usize;
        pub fn quag_step_segments(total: usize, width: usize, out: *mut quag_span, max: usize) -> usize;
        pub fn quag_step_halves(i: usize, done: usize, current: f64, w: usize) -> usize;
        pub fn quag_usage_status(ratio: f64) -> i32;

        pub fn quag_shares(weights: *const f64, out: *mut f64, n: usize);
        pub fn quag_ruler_step(span: f64, ticks: f64) -> f64;
        pub fn quag_nudge_point(xy: *mut f64, n: usize, i: usize, dx: f64, dy: f64, x: *const f64, y: *const f64);
    }
}

use ffi::{quag_binding, quag_span, quag_str};

fn view(s: &str) -> quag_str { quag_str { ptr: s.as_ptr().cast(), len: s.len() } }

/// A C function that writes text into a buffer and returns the length it needs.
fn text(f: impl Fn(*mut c_char, usize) -> usize) -> String {
    let mut buf = [0u8; 64];
    let n = f(buf.as_mut_ptr().cast(), buf.len());
    let bytes = if n < buf.len() {
        buf[..n].to_vec()
    } else {
        let mut v = vec![0u8; n + 1];
        let n = f(v.as_mut_ptr().cast(), v.len());
        v.truncate(n);
        v
    };
    String::from_utf8(bytes).unwrap_or_else(|e| String::from_utf8_lossy(e.as_bytes()).into_owned())
}

/// A static C string (the core's tables live for the whole program).
fn stat(p: *const c_char) -> &'static str {
    if p.is_null() { return ""; }
    // SAFETY: the core returns pointers to its static, NUL-terminated UTF-8 tables.
    unsafe { CStr::from_ptr(p) }.to_str().unwrap_or("")
}

/// The part `span` of `s` (the core only cuts at character boundaries of valid UTF-8).
fn part(s: &str, sp: quag_span) -> &str { s.get(sp.start..sp.start + sp.len).unwrap_or("") }

fn status(code: i32) -> Option<Status> {
    match code { 1 => Some(Status::Ok), 2 => Some(Status::Warn), 3 => Some(Status::Err), 4 => Some(Status::Info), _ => None }
}

/// Status → the core's code.
pub(crate) fn status_code(s: Status) -> i32 {
    match s { Status::Ok => 1, Status::Warn => 2, Status::Err => 3, Status::Info => 4 }
}

// ───────────── palette, motion, layout ─────────────

/// The core's version (`core/include/quag.h`).
pub fn version() -> &'static str { stat(unsafe { ffi::quag_version() }) }
/// 0xRRGGBB of the core's palette color number `c` (the order of `quag_color`).
pub fn rgb(c: i32) -> u32 { unsafe { ffi::quag_rgb(c) } }
/// The nearest xterm-256 color, for terminals without truecolor.
pub fn nearest_256(r: u8, g: u8, b: u8) -> u8 { unsafe { ffi::quag_nearest_256(u32::from(r) << 16 | u32::from(g) << 8 | u32::from(b)) } }
/// How many label colors there are (blue … sand).
pub const LABEL_COUNT: usize = 8;
/// 0xRRGGBB of label `i` (None when out of range).
pub fn label_rgb(i: usize) -> Option<u32> { (i < LABEL_COUNT).then(|| unsafe { ffi::quag_label_rgb(i as i32) }) }
/// "#F28DB2" ("" when out of range).
pub fn label_hex(i: usize) -> &'static str { if i < LABEL_COUNT { stat(unsafe { ffi::quag_label_hex(i as i32) }) } else { "" } }
/// "pink" ("" when out of range).
pub fn label_name(i: usize) -> &'static str { if i < LABEL_COUNT { stat(unsafe { ffi::quag_label_name(i as i32) }) } else { "" } }
/// The label with this name (any case): what an app saves is the name.
pub fn label_of(name: &str) -> Option<usize> { usize::try_from(unsafe { ffi::quag_label_of(view(name)) }).ok() }
/// ✓ ! ✗ i
pub fn status_icon(s: Status) -> &'static str { stat(unsafe { ffi::quag_status_icon(status_code(s)) }) }
/// Ticks after `elapsed_ms` of a clock.
pub fn ticks(elapsed_ms: u64) -> usize { unsafe { ffi::quag_ticks(elapsed_ms) as usize } }
/// How many ticks `ms` lasts.
pub fn ticks_in(ms: u64) -> usize { unsafe { ffi::quag_ticks_in(ms) as usize } }
/// The spinner frame for `tick`.
pub fn spinner(tick: usize) -> &'static str { stat(unsafe { ffi::quag_spinner(tick as u64) }) }
/// 0 Narrow, 1 Medium, 2 Wide.
pub fn size_class(cols: u16) -> i32 { unsafe { ffi::quag_size_class_of(u32::from(cols)) } }

// ───────────── text ─────────────

/// Terminal cells the text takes.
pub fn width(s: &str) -> usize { unsafe { ffi::quag_width(view(s)) } }
/// Unicode characters.
pub fn chars(s: &str) -> usize { unsafe { ffi::quag_chars(view(s)) } }
/// Cut to `room` cells, ending with `…` when cut.
pub fn truncate(s: &str, room: usize) -> String {
    let mut ell = false;
    let keep = unsafe { ffi::quag_truncate(view(s), room, &mut ell) };
    let mut t = s.get(..keep).unwrap_or("").to_string();
    if ell { t.push('…'); }
    t
}
/// Word-wrapped lines of at most `width` cells (a longer word gets a line of its own).
pub fn wrap(s: &str, width: usize) -> Vec<&str> {
    let mut lines = vec![quag_span::default(); 16];
    let mut n = unsafe { ffi::quag_wrap(view(s), width, lines.as_mut_ptr(), lines.len()) };
    if n > lines.len() {
        lines.resize(n, quag_span::default());
        n = unsafe { ffi::quag_wrap(view(s), width, lines.as_mut_ptr(), lines.len()) };
    }
    lines[..n].iter().map(|sp| part(s, *sp)).collect()
}
/// `needle` in `hay`, ignoring case (ASCII and Latin-1 letters).
pub fn contains_fold(hay: &str, needle: &str) -> bool { unsafe { ffi::quag_contains_fold(view(hay), view(needle)) } }

// ───────────── formats ─────────────

pub fn bytes(b: u64) -> String { text(|o, c| unsafe { ffi::quag_fmt_bytes(o, c, b) }) }
pub fn bytes_of(used: u64, limit: u64) -> String { text(|o, c| unsafe { ffi::quag_fmt_bytes_of(o, c, used, limit) }) }
pub fn age(secs: u64) -> String { text(|o, c| unsafe { ffi::quag_fmt_age(o, c, secs) }) }
pub fn uptime(secs: u64) -> String { text(|o, c| unsafe { ffi::quag_fmt_uptime(o, c, secs) }) }
pub fn num(v: f64, unit: &str) -> String { text(|o, c| unsafe { ffi::quag_fmt_num(o, c, v, view(unit)) }) }
/// `▲ +12.0%` and its status (good way → Ok, bad → Err, no change → None).
pub fn delta(change: f64, higher_is_better: bool) -> (String, Option<Status>) {
    (text(|o, c| unsafe { ffi::quag_fmt_delta(o, c, change) }), status(unsafe { ffi::quag_delta_status(change, higher_is_better) }))
}
/// `updated 3s ago` (None) or `stale 45s` (Warn).
pub fn freshness(age_secs: u64, stale_after: u64) -> (String, Option<Status>) {
    (text(|o, c| unsafe { ffi::quag_fmt_freshness(o, c, age_secs, stale_after) }), status(unsafe { ffi::quag_freshness_status(age_secs, stale_after) }))
}
/// An id or digest shortened to 12 characters, `sha256:` dropped.
pub fn short_id(id: &str) -> &str { part(id, unsafe { ffi::quag_short_id(view(id)) }) }
/// `••••••••3f9a`
pub fn secret(value: &str) -> String { text(|o, c| unsafe { ffi::quag_fmt_secret(o, c, view(value)) }) }

/// A run state for the core: 0 running … 5 paused, 6 exited (n = code), 7 flapping (n = restarts).
#[derive(Clone, Copy, Debug)]
pub struct Run { pub kind: i32, pub n: i32 }
impl Run {
    pub fn label(self) -> String { text(|o, c| unsafe { ffi::quag_fmt_run(o, c, self.kind, self.n) }) }
    pub fn status(self) -> Option<Status> { status(unsafe { ffi::quag_run_status(self.kind, self.n) }) }
    pub fn busy(self) -> bool { unsafe { ffi::quag_run_busy(self.kind) } }
    pub fn up(self) -> bool { unsafe { ffi::quag_run_up(self.kind) } }
}

// ───────────── keymap ─────────────

/// A binding as the core sees it.
#[derive(Clone, Copy, Debug, Default)]
pub struct KeyRow<'a> { pub key: &'a str, pub group: &'a str, pub hint: &'a str, pub command: &'a str, pub danger: bool }

fn rows(km: &[KeyRow]) -> Vec<quag_binding> {
    let e = view("");
    km.iter().map(|b| quag_binding {
        key: view(b.key), what: e, group: view(b.group), hint: view(b.hint), command: view(b.command), action: e, danger: b.danger,
    }).collect()
}

fn indexes(f: impl Fn(*mut usize, usize) -> usize) -> Vec<usize> {
    let mut v = vec![0usize; 32];
    let n = f(v.as_mut_ptr(), v.len());
    if n > v.len() { v.resize(n, 0); f(v.as_mut_ptr(), v.len()); }
    v.truncate(n);
    v
}

/// `key` is the binding's key or one of its space-separated alternatives.
pub fn key_matches(binding_key: &str, key: &str) -> bool { unsafe { ffi::quag_key_matches(view(binding_key), view(key)) } }
/// The first binding `key` matches.
pub fn keymap_find(km: &[KeyRow], key: &str) -> Option<usize> {
    let r = rows(km);
    usize::try_from(unsafe { ffi::quag_keymap_find(r.as_ptr(), r.len(), view(key)) }).ok()
}
/// Bindings with a hint (status bar), in order.
pub fn keymap_hints(km: &[KeyRow]) -> Vec<usize> {
    let r = rows(km);
    indexes(|o, m| unsafe { ffi::quag_keymap_hints(r.as_ptr(), r.len(), o, m) })
}
/// Commands matching `query` (ignoring case), danger ones last (palette).
pub fn keymap_commands(km: &[KeyRow], query: &str) -> Vec<usize> {
    let r = rows(km);
    indexes(|o, m| unsafe { ffi::quag_keymap_commands(r.as_ptr(), r.len(), view(query), o, m) })
}
/// The first binding of each group, in first-seen order (help).
pub fn keymap_groups(km: &[KeyRow]) -> Vec<usize> {
    let r = rows(km);
    indexes(|o, m| unsafe { ffi::quag_keymap_groups(r.as_ptr(), r.len(), o, m) })
}

// ───────────── navigation ─────────────

/// 0 up, 1 down, 2 left, 3 right.
pub fn grid_move(i: usize, dir: i32, cols: usize, n: usize) -> usize { unsafe { ffi::quag_grid_move(i, dir, cols, n) } }
pub fn grid_cols(width: usize, tile: usize, gap: usize) -> usize { unsafe { ffi::quag_grid_cols(width, tile, gap) } }
pub fn button_step(i: usize, n: usize, dir: i32) -> usize { unsafe { ffi::quag_button_step(i, n, dir) } }
pub fn button_press(i: usize, n: usize) -> Option<usize> { usize::try_from(unsafe { ffi::quag_button_press(i, n) }).ok() }

// ───────────── selection: several items of a list, lines of a diff ─────────────
// The masks are `[bool]`, one per item: a bool is one byte, and the core only ever writes 0 or 1 into it.

/// How a click selects: Ctrl (toggle) and Shift (range), as the keyboard or mouse says.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct SelectMods { pub toggle: bool, pub range: bool }

impl SelectMods {
    fn bits(self) -> u32 { u32::from(self.toggle) | (u32::from(self.range) << 1) }
}

/// A click on item `i`: only it (plain), in or out (toggle), or from the anchor (range). Returns the new anchor.
pub fn select_click(sel: &mut [bool], anchor: Option<usize>, i: usize, mods: SelectMods) -> Option<usize> {
    let a = unsafe { ffi::quag_select_click(sel.as_mut_ptr().cast(), sel.len(), anchor.unwrap_or(usize::MAX), i, mods.bits()) };
    (a != usize::MAX).then_some(a)
}

/// ↑ ↓ by `delta` from `cursor`; with `extend` (Shift) the selection runs from the anchor. Returns the new cursor
/// (without `extend` it is the new anchor too).
pub fn select_move(sel: &mut [bool], anchor: Option<usize>, cursor: usize, delta: isize, extend: bool) -> usize {
    unsafe { ffi::quag_select_move(sel.as_mut_ptr().cast(), sel.len(), anchor.unwrap_or(usize::MAX), cursor, delta, extend) }
}

/// Where a menu opened at (`x`, `y`) goes (right-click, or the Menu key under the item): right of and below the
/// point, flipped when it doesn't fit, inside the screen. Any unit: cells here, pixels on the desktop.
pub fn menu_place(at: (f64, f64), size: (f64, f64), screen: (f64, f64)) -> (f64, f64) {
    let (mut x, mut y) = (0.0, 0.0);
    unsafe { ffi::quag_menu_place(at.0, at.1, size.0, size.1, screen.0, screen.1, &mut x, &mut y) };
    (x, y)
}

/// Ctrl A.
pub fn select_all(sel: &mut [bool]) { unsafe { ffi::quag_select_all(sel.as_mut_ptr().cast(), sel.len()) } }

/// A click or drag over diff lines `from`..=`to`: each pickable line takes the opposite of `from`'s state.
pub fn pick_range(picked: &mut [bool], pickable: &[bool], from: usize, to: usize) {
    let n = picked.len().min(pickable.len());
    unsafe { ffi::quag_pick_range(picked.as_mut_ptr().cast(), pickable.as_ptr().cast(), n, from, to) }
}

/// A hunk's handle: all of its pickable lines picked → none, else all.
pub fn pick_block(picked: &mut [bool], pickable: &[bool], from: usize, to: usize) {
    let n = picked.len().min(pickable.len());
    unsafe { ffi::quag_pick_block(picked.as_mut_ptr().cast(), pickable.as_ptr().cast(), n, from, to) }
}

/// How much of `from`..=`to` is picked, for a checkbox.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Picked { None, Some, All }

pub fn pick_state(picked: &[bool], pickable: &[bool], from: usize, to: usize) -> Picked {
    let n = picked.len().min(pickable.len());
    match unsafe { ffi::quag_pick_state(picked.as_ptr().cast(), pickable.as_ptr().cast(), n, from, to) } {
        2 => Picked::All,
        1 => Picked::Some,
        _ => Picked::None,
    }
}

/// The selection of a list that can hold several items: which are selected, the anchor of Shift ranges and the
/// cursor (the focused item). Keep one per list; `resize` when the items change.
#[derive(Clone, Debug, Default)]
pub struct Selection { sel: Vec<bool>, anchor: Option<usize>, cursor: usize }

impl Selection {
    pub fn new(n: usize) -> Self { Selection { sel: vec![false; n], anchor: None, cursor: 0 } }
    /// The items changed: the selection keeps what it can, the cursor stays inside.
    pub fn resize(&mut self, n: usize) {
        self.sel.resize(n, false);
        self.cursor = self.cursor.min(n.saturating_sub(1));
        if self.anchor.is_some_and(|a| a >= n) { self.anchor = None; }
    }
    pub fn click(&mut self, i: usize, mods: SelectMods) {
        self.anchor = select_click(&mut self.sel, self.anchor, i, mods);
        if i < self.sel.len() { self.cursor = i; }
    }
    /// ↑ ↓ (and Shift ↑ ↓ with `extend`).
    pub fn step(&mut self, delta: isize, extend: bool) {
        let anchor = self.anchor.or(Some(self.cursor));
        self.cursor = select_move(&mut self.sel, anchor, self.cursor, delta, extend);
        self.anchor = if extend { anchor } else { Some(self.cursor) };
    }
    pub fn all(&mut self) { select_all(&mut self.sel); }
    pub fn clear(&mut self) { self.sel.iter_mut().for_each(|s| *s = false); }
    pub fn is(&self, i: usize) -> bool { self.sel.get(i).copied().unwrap_or(false) }
    pub fn cursor(&self) -> usize { self.cursor }
    /// The selected items, in order.
    pub fn items(&self) -> Vec<usize> { self.sel.iter().enumerate().filter(|(_, s)| **s).map(|(i, _)| i).collect() }
}

// ───────────── progress ─────────────

pub fn progress_cells(f: f64, width: usize) -> usize { unsafe { ffi::quag_progress_cells(f, width) } }
pub fn progress_halves(f: f64, width: usize) -> usize { unsafe { ffi::quag_progress_halves(f, width) } }
pub fn progress_eighths(f: f64, width: usize) -> usize { unsafe { ffi::quag_progress_eighths(f, width) } }
/// Each step's `(x, width)` in a bar `width` wide.
pub fn step_segments(total: usize, width: usize) -> Vec<(usize, usize)> {
    let n = total.max(1);
    let mut v = vec![quag_span::default(); n];
    unsafe { ffi::quag_step_segments(total, width, v.as_mut_ptr(), v.len()) };
    v.iter().map(|s| (s.start, s.len)).collect()
}
pub fn step_halves(i: usize, done: usize, current: f64, w: usize) -> usize { unsafe { ffi::quag_step_halves(i, done, current, w) } }
pub fn usage_status(ratio: f64) -> Option<Status> { status(unsafe { ffi::quag_usage_status(ratio) }) }

// ───────────── game design ─────────────

pub fn shares(weights: &[f64]) -> Vec<f64> {
    let mut out = vec![0.0; weights.len()];
    unsafe { ffi::quag_shares(weights.as_ptr(), out.as_mut_ptr(), weights.len()) };
    out
}
pub fn ruler_step(span: f64, ticks: f64) -> f64 { unsafe { ffi::quag_ruler_step(span, ticks) } }
pub fn nudge_point(points: &mut [(f64, f64)], i: usize, dx: f64, dy: f64, x: [f64; 2], y: [f64; 2]) {
    let mut xy: Vec<f64> = points.iter().flat_map(|p| [p.0, p.1]).collect();
    unsafe { ffi::quag_nudge_point(xy.as_mut_ptr(), points.len(), i, dx, dy, x.as_ptr(), y.as_ptr()) };
    for (k, p) in points.iter_mut().enumerate() { *p = (xy[2 * k], xy[2 * k + 1]); }
}

