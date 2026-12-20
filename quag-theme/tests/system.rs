//! System checks: the stacks agree with each other, and the palette stays readable.
//! - Colors: Rust palette = CSS tokens (solid/web/quag.css); Unreal (QuagStyle.h) reads them from the C core.
//! - Constants: every name defined in both `src/consts.rs` and `solid/src/constants.ts` has the same value
//!   (same for the two demo consts files).
//! - Contrast: WCAG ratios for each text role on each background it's used on (DESIGN.md roles).

use quag_theme::hex;
use std::collections::BTreeMap;

const ROOT: &str = env!("CARGO_MANIFEST_DIR");

fn read(rel: &str) -> String {
    std::fs::read_to_string(format!("{ROOT}/{rel}")).unwrap_or_else(|e| panic!("{rel}: {e}"))
}

/// The Rust palette, by name.
fn palette() -> BTreeMap<&'static str, &'static str> {
    BTreeMap::from([
        ("BG", hex::BG), ("SURFACE", hex::SURFACE), ("RAISED", hex::RAISED), ("BORDER", hex::BORDER),
        ("TEXT", hex::TEXT), ("MUTED", hex::MUTED), ("FAINT", hex::FAINT),
        ("QUAG", hex::QUAG), ("QUAG_HI", hex::QUAG_HI), ("BODY", hex::BODY), ("GILL", hex::GILL),
        ("GILL_DEEP", hex::GILL_DEEP), ("NAVY", hex::NAVY), ("OK", hex::OK), ("WARN", hex::WARN), ("ERR", hex::ERR),
    ])
}

fn rgb(hex: &str) -> u32 { u32::from_str_radix(hex.trim_start_matches('#'), 16).unwrap() }

// ───────────── colors ─────────────

#[test]
fn css_tokens_match_palette() {
    let css = read("solid/web/quag.css");
    for (name, value) in palette() {
        let token = format!("--q-{}:", name.to_lowercase().replace('_', "-"));
        let line = css.lines().find(|l| l.trim_start().starts_with(&token)).unwrap_or_else(|| panic!("quag.css has no {token}"));
        let got = line.split(':').nth(1).unwrap().split(';').next().unwrap().trim();
        assert_eq!(got.to_uppercase(), value.to_uppercase(), "{token} in quag.css ≠ Rust {name}");
    }
}

#[test]
fn unreal_colors_come_from_the_core() {
    // `inline FLinearColor QuagHi()   { return FromCore(QUAG_COLOR_QUAG_HI); }`: the name matches the core color, and no
    // color is written by hand (tints add an alpha to a core color).
    let h = read("unreal/QuagStyle/Source/QuagStyle/Public/QuagStyle.h");
    let block = h.split("namespace QuagColors").nth(1).expect("QuagColors").split("\n}").next().unwrap();
    // labels are read from the core's label table (quag_label_rgb), like the palette
    assert!(!block.contains("Label(int32 I)") || block.contains("quag_label_rgb(I)"), "QuagColors::Label must read quag_label_rgb");
    for line in block.lines().filter(|l| l.contains("inline FLinearColor") && !l.contains("FromCore(quag_color") && !l.contains("Label(int32 I)")) {
        assert!(line.contains("FromCore(QUAG_COLOR_"), "QuagColors writes a color by hand: {}", line.trim());
    }
    let mut checked = 0;
    for line in block.lines() {
        let Some((head, rest)) = line.split_once("{ return FromCore(QUAG_COLOR_") else { continue };
        let name = head.split_whitespace().last().unwrap().trim_end_matches("()");
        let color: String = rest.chars().take_while(|c| c.is_ascii_uppercase() || *c == '_').collect();
        if rest[color.len()..].starts_with(',') { continue } // a tint (QuagSoft = QUAG + alpha)
        let snake: String = name.chars().enumerate().flat_map(|(i, c)| {
            if c.is_uppercase() && i > 0 { vec!['_', c] } else { vec![c.to_ascii_uppercase()] }
        }).collect();
        assert_eq!(snake, color, "QuagColors::{name}() reads QUAG_COLOR_{color}");
        assert!(palette().contains_key(color.as_str()), "QUAG_COLOR_{color} isn't a palette color");
        checked += 1;
    }
    assert!(checked >= 12, "only {checked} Unreal colors found: did the header's format change?");
}

// ───────────── constants ─────────────

/// `NAME → value` for simple literal constants (numbers, strings). Expressions (`60 * MINUTE`) are skipped.
fn literals(src: &str, prefix: &str) -> BTreeMap<String, String> {
    let mut m = BTreeMap::new();
    for line in src.lines().map(str::trim) {
        let Some(rest) = line.strip_prefix(prefix) else { continue };
        let Some((lhs, rhs)) = rest.split_once('=') else { continue };
        let name = lhs.split(':').next().unwrap().trim().to_string();
        let v = rhs.trim().trim_end_matches(';').trim().trim_end_matches(" as const").to_string();
        let v = v.strip_prefix("Duration::from_millis(").map(|x| x.trim_end_matches(')').to_string()).unwrap_or(v);
        let num = v.replace('_', "").parse::<f64>();
        if let Ok(n) = num { m.insert(name, format!("{n}")); }
        else if v.starts_with('"') && v.ends_with('"') || v.starts_with('\'') && v.ends_with('\'') { m.insert(name, v.trim_matches(['"', '\'']).to_string()); }
    }
    m
}

fn same_values(rust: &str, ts: &str, min_shared: usize) {
    let r = literals(&read(rust), "pub const ");
    let t = literals(&read(ts), "export const ");
    let shared: Vec<_> = r.keys().filter(|k| t.contains_key(*k)).collect();
    assert!(shared.len() >= min_shared, "{rust} and {ts} share only {} constants: {shared:?}", shared.len());
    for k in shared {
        assert_eq!(r[k], t[k], "{k}: {rust} has {} but {ts} has {}", r[k], t[k]);
    }
}

/// Unreal: `constexpr float UsageWarn = 0.8f;` → `USAGE_WARN → 0.8`.
fn unreal_literals(src: &str) -> BTreeMap<String, String> {
    let mut m = BTreeMap::new();
    for line in src.lines().map(str::trim) {
        let Some(rest) = line.strip_prefix("constexpr ") else { continue };
        let Some((lhs, rhs)) = rest.split_once('=') else { continue };
        let name = lhs.split_whitespace().last().unwrap();
        let snake: String = name.chars().enumerate().flat_map(|(i, c)| {
            if c.is_uppercase() && i > 0 { vec!['_', c] } else { vec![c.to_ascii_uppercase()] }
        }).collect();
        let v = rhs.trim().trim_end_matches(';').trim().trim_end_matches('f');
        if let Ok(n) = v.parse::<f64>() { m.insert(snake, format!("{n}")); }
    }
    m
}

#[test]
fn unreal_constants_match_rust() {
    let r = literals(&read("src/consts.rs"), "pub const ");
    let u = unreal_literals(&read("unreal/QuagStyle/Source/QuagStyle/Public/QuagStyle.h"));
    assert!(u.len() >= 7, "only {} QuagConsts found: did the header's format change?", u.len());
    for (k, v) in &u {
        let want = r.get(k).unwrap_or_else(|| panic!("QuagConsts has {k}, which src/consts.rs doesn't"));
        assert_eq!(v, want, "{k}: Unreal has {v} but src/consts.rs has {want}");
    }
}

#[test]
fn library_constants_match_between_stacks() {
    same_values("src/consts.rs", "solid/src/constants.ts", 10);
}

#[test]
fn demo_constants_match_between_stacks() {
    same_values("examples/explorer/consts.rs", "solid/explorer/consts.ts", 5);
}

// ───────────── contrast ─────────────

fn luminance(c: u32) -> f64 {
    let ch = |v: u32| {
        let s = v as f64 / 255.0;
        if s <= 0.03928 { s / 12.92 } else { ((s + 0.055) / 1.055).powf(2.4) }
    };
    0.2126 * ch(c >> 16 & 255) + 0.7152 * ch(c >> 8 & 255) + 0.0722 * ch(c & 255)
}

fn contrast(a: &str, b: &str) -> f64 {
    let (x, y) = (luminance(rgb(a)), luminance(rgb(b)));
    (x.max(y) + 0.05) / (x.min(y) + 0.05)
}

/// WCAG AA for normal text.
const AA_TEXT: f64 = 4.5;
/// WCAG for large text, icons and UI parts; also our floor for placeholder / disabled text.
const AA_LARGE: f64 = 3.0;

#[test]
fn text_roles_are_readable_on_every_background() {
    let p = palette();
    let backgrounds = ["BG", "SURFACE", "RAISED"];
    // every color DESIGN.md allows for text
    for fg in ["TEXT", "MUTED", "QUAG", "BODY", "GILL", "OK", "WARN", "ERR"] {
        for bg in backgrounds {
            let r = contrast(p[fg], p[bg]);
            assert!(r >= AA_TEXT, "{fg} on {bg} = {r:.2}:1, needs {AA_TEXT}");
        }
    }
    // FAINT: placeholders and disabled only (WCAG exempts disabled; we still keep 3:1)
    for bg in backgrounds {
        let r = contrast(p["FAINT"], p[bg]);
        assert!(r >= AA_LARGE, "FAINT on {bg} = {r:.2}:1, needs {AA_LARGE}");
    }
}

#[test]
fn dark_text_on_colored_fills_is_readable() {
    let p = palette();
    // primary button, CRIT badge, Segmented active, secondary button (TEXT on BORDER)
    for (fg, bg) in [("BG", "QUAG"), ("BG", "QUAG_HI"), ("BG", "ERR"), ("TEXT", "BORDER"), ("MUTED", "BORDER")] {
        let r = contrast(p[fg], p[bg]);
        assert!(r >= AA_TEXT, "{fg} on {bg} = {r:.2}:1, needs {AA_TEXT}");
    }
}

#[test]
fn focus_ring_stands_out() {
    let p = palette();
    for bg in ["BG", "SURFACE", "RAISED"] {
        assert!(contrast(p["QUAG"], p[bg]) >= AA_LARGE, "focus (QUAG) on {bg}");
    }
}

/// One animation clock: Rust `motion::TICK_MS` = CSS `--q-tick` = Solid `TICK_MS`, so spinners turn at one speed everywhere.
#[test]
fn motion_tick_matches() {
    let tick = quag_theme::consts::motion::TICK_MS;
    assert!(read("solid/web/quag.css").contains(&format!("--q-tick: {tick}ms;")), "quag.css --q-tick ≠ Rust TICK_MS");
    assert!(read("solid/src/constants.ts").contains(&format!("export const TICK_MS = {tick};")), "constants.ts TICK_MS ≠ Rust");
}

// ───────────── the C core ─────────────

/// `#define QUAG_NAME value` → NAME → value (numbers and strings).
fn c_defines(src: &str) -> BTreeMap<String, String> {
    let mut m = BTreeMap::new();
    for line in src.lines() {
        let Some(rest) = line.trim().strip_prefix("#define QUAG_") else { continue };
        let mut it = rest.splitn(2, char::is_whitespace);
        let (Some(name), Some(v)) = (it.next(), it.next()) else { continue };
        let v = v.trim();
        if let Ok(x) = v.parse::<f64>() { m.insert(name.to_string(), format!("{x}")); }
        else if v.starts_with('"') { m.insert(name.to_string(), v.trim_matches('"').to_string()); }
    }
    m
}

#[test]
fn c_core_matches_rust() {
    use quag_theme::consts::{format as F, glyph as G, layout as L, motion as M, rules as R};
    let defs = c_defines(&read("core/include/quag.h"));
    let want: [(&str, f64); 15] = [
        ("TICK_MS", M::TICK_MS as f64), ("SPINNER_FRAMES", G::SPINNER.len() as f64),
        ("WIDE_COLS", L::WIDE_COLS.into()), ("MEDIUM_COLS", L::MEDIUM_COLS.into()),
        ("BYTES_STEP", F::BYTES_STEP), ("ONE_DECIMAL_BELOW", F::ONE_DECIMAL_BELOW), ("NOW_SECS", F::NOW_SECS as f64),
        ("SHORT_ID_LEN", F::SHORT_ID_LEN as f64), ("SECRET_TAIL", F::SECRET_TAIL as f64), ("SECRET_MASK_MAX", F::SECRET_MASK_MAX as f64),
        ("STALE_AFTER_SECS", R::STALE_AFTER_SECS as f64), ("FLAPPING_RESTARTS", R::FLAPPING_RESTARTS.into()),
        ("EIGHTHS", G::EIGHTHS as f64), ("USAGE_WARN", R::USAGE_WARN), ("USAGE_ERR", R::USAGE_ERR),
    ];
    for (name, v) in want {
        assert_eq!(defs.get(name).map(String::as_str), Some(format!("{v}").as_str()), "quag.h QUAG_{name} ≠ Rust");
    }
    // the core's palette, in quag_color order
    let order = ["BG", "SURFACE", "RAISED", "BORDER", "TEXT", "MUTED", "FAINT", "QUAG", "QUAG_HI", "BODY", "GILL", "GILL_DEEP", "NAVY", "OK", "WARN", "ERR"];
    let p = palette();
    for (i, name) in order.iter().enumerate() {
        assert_eq!(quag_theme::core::rgb(i as i32), rgb(p[name]), "core palette {name} ≠ Rust");
    }
    assert_eq!(quag_theme::core::rgb(order.len() as i32), 0, "the core has more colors than Rust");
    // one version: VERSION file = quag.h = the compiled core
    let version = std::fs::read_to_string(format!("{ROOT}/../VERSION")).unwrap().trim().to_string();
    assert_eq!(defs.get("VERSION"), Some(&version), "quag.h QUAG_VERSION ≠ VERSION");
    assert_eq!(quag_theme::core::version(), version);
}

#[test]
fn one_version_everywhere() {
    let version = std::fs::read_to_string(format!("{ROOT}/../VERSION")).unwrap().trim().to_string();
    assert_eq!(env!("CARGO_PKG_VERSION"), version, "Cargo.toml version ≠ VERSION (tools/bump.sh)");
    let pkg = read("solid/package.json");
    assert!(pkg.contains(&format!("\"version\": \"{version}\"")), "solid/package.json version ≠ VERSION (tools/bump.sh)");
    let uplugin = read("unreal/QuagStyle/QuagStyle.uplugin");
    assert!(uplugin.contains(&format!("\"VersionName\": \"{version}\"")), "QuagStyle.uplugin VersionName ≠ VERSION (tools/bump.sh)");
    if let Ok(py) = std::fs::read_to_string(format!("{ROOT}/python/pyproject.toml")) {
        assert!(py.contains(&format!("\nversion = \"{version}\"")), "python/pyproject.toml version ≠ VERSION (tools/bump.sh)");
    }
    let changelog = std::fs::read_to_string(format!("{ROOT}/../CHANGELOG.md")).unwrap();
    assert!(changelog.contains(&format!("\n## {version}\n")), "CHANGELOG.md has no section for {version}");
}
