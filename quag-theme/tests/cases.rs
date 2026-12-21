//! The shared cases (`core/cases.tsv`), through this crate's API: what Rust apps get is what every stack gets.

use quag_theme::{core, Status};

const ROOT: &str = env!("CARGO_MANIFEST_DIR");

fn arg(s: &str) -> &str { if s == "\"\"" { "" } else { s } }
fn n<T: std::str::FromStr>(s: &str) -> T where T::Err: std::fmt::Debug { s.parse().unwrap_or_else(|e| panic!("{s}: {e:?}")) }
fn f(s: &str) -> f64 { if s.eq_ignore_ascii_case("nan") { f64::NAN } else { n(s) } }
fn status(s: Option<Status>) -> &'static str {
    match s { None => "none", Some(Status::Ok) => "ok", Some(Status::Warn) => "warn", Some(Status::Err) => "err", Some(Status::Info) => "info" }
}
fn dir(s: &str) -> i32 { match s { "up" => 0, "down" => 1, "left" => 2, _ => 3 } }
fn floats(s: &str) -> Vec<f64> { s.split('|').map(f).collect() }
fn points(s: &str) -> Vec<(f64, f64)> {
    s.split('|').map(|p| { let (x, y) = p.split_once(':').unwrap(); (f(x), f(y)) }).collect()
}
fn range(s: &str) -> [f64; 2] { let (a, b) = s.split_once(':').unwrap(); [f(a), f(b)] }
fn join<T: ToString>(v: impl IntoIterator<Item = T>) -> String { v.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join("|") }
/// A selection mask "0110" (`""`: no items) and back.
fn mask(s: &str) -> Vec<bool> { arg(s).chars().map(|c| c == '1').collect() }
fn unmask(m: &[bool]) -> String { m.iter().map(|b| if *b { '1' } else { '0' }).collect() }
fn anchor(s: &str) -> Option<usize> { Some(n(s)) }
fn close(a: &[f64], b: &[f64]) -> bool { a.len() == b.len() && a.iter().zip(b).all(|(x, y)| (x - y).abs() <= 1e-9) }

#[test]
fn shared_cases() {
    let text = std::fs::read_to_string(format!("{ROOT}/core/cases.tsv")).unwrap();
    let mut km: Vec<[String; 5]> = Vec::new(); // key group hint command danger
    let (mut failures, mut checks) = (Vec::new(), 0);
    for (no, line) in text.lines().enumerate() {
        if line.is_empty() || line.starts_with('#') { continue; }
        let c: Vec<&str> = line.split('\t').collect();
        let rows: Vec<core::KeyRow> = km.iter().map(|b| core::KeyRow { key: &b[0], group: &b[1], hint: &b[2], command: &b[3], danger: b[4] == "true" }).collect();
        let (want, got): (String, String) = match c[0] {
            "width" => (c[2].into(), core::width(arg(c[1])).to_string()),
            "truncate" => (arg(c[3]).into(), core::truncate(arg(c[1]), n(c[2]))),
            "wrap" => (arg(c[3]).into(), core::wrap(arg(c[1]), n(c[2])).join("|")),
            "contains_fold" => (c[3].into(), core::contains_fold(arg(c[1]), arg(c[2])).to_string()),
            "fmt_bytes" => (c[2].into(), core::bytes(n(c[1]))),
            "fmt_bytes_of" => (c[3].into(), core::bytes_of(n(c[1]), n(c[2]))),
            "fmt_age" => (c[2].into(), core::age(n(c[1]))),
            "fmt_uptime" => (c[2].into(), core::uptime(n(c[1]))),
            "fmt_num" => (c[3].into(), core::num(f(c[1]), arg(c[2]))),
            "fmt_delta" => (c[2].into(), core::delta(f(c[1]), true).0),
            "delta_status" => (c[3].into(), status(core::delta(f(c[1]), c[2] == "true").1).into()),
            "freshness" => {
                let (t, s) = core::freshness(n(c[1]), n(c[2]));
                (format!("{}|{}", c[3], c[4]), format!("{t}|{}", status(s)))
            }
            "short_id" => (c[2].into(), core::short_id(arg(c[1])).into()),
            "secret" => (c[2].into(), core::secret(arg(c[1]))),
            "run" => {
                let kinds = ["running", "starting", "stopping", "restarting", "stopped", "paused", "exited", "flapping"];
                let r = core::Run { kind: kinds.iter().position(|k| *k == c[1]).unwrap() as i32, n: n(c[2]) };
                (c[3..7].join("|"), format!("{}|{}|{}|{}", r.label(), status(r.status()), r.busy(), r.up()))
            }
            "binding" => {
                km.push([arg(c[1]).into(), arg(c[3]).into(), arg(c[4]).into(), arg(c[5]).into(), c[7].into()]);
                continue;
            }
            "km_find" => (c[2].into(), core::keymap_find(&rows, arg(c[1])).map_or("-1".into(), |i| i.to_string())),
            "km_hints" => (c[1].into(), join(core::keymap_hints(&rows))),
            "km_groups" => (c[1].into(), join(core::keymap_groups(&rows))),
            "km_commands" => (c[2].into(), join(core::keymap_commands(&rows, arg(c[1])))),
            "key_matches" => (c[3].into(), core::key_matches(arg(c[1]), arg(c[2])).to_string()),
            "grid_move" => (c[5].into(), core::grid_move(n(c[1]), dir(c[2]), n(c[3]), n(c[4])).to_string()),
            "menu_place" => {
                let (x, y) = core::menu_place((f(c[1]), f(c[2])), (f(c[3]), f(c[4])), (f(c[5]), f(c[6])));
                (c[7].into(), format!("{x}:{y}"))
            }
            "select_click" => {
                let mut m = mask(c[1]);
                let mods = core::SelectMods { toggle: c[4].contains("toggle"), range: c[4].contains("range") };
                let a = core::select_click(&mut m, anchor(c[2]), n(c[3]), mods);
                (format!("{}|{}", arg(c[5]), c[6]), format!("{}|{}", unmask(&m), a.map_or("9".into(), |a| a.to_string())))
            }
            "select_move" => {
                let mut m = mask(c[1]);
                let cur = core::select_move(&mut m, anchor(c[2]), n(c[3]), c[4].parse().unwrap(), c[5] == "true");
                (format!("{}|{}", arg(c[6]), c[7]), format!("{}|{cur}", unmask(&m)))
            }
            "select_all" => { let mut m = mask(c[1]); core::select_all(&mut m); (arg(c[2]).into(), unmask(&m)) }
            "pick_range" | "pick_block" => {
                let (mut m, p) = (mask(c[1]), mask(c[2]));
                if c[0] == "pick_range" { core::pick_range(&mut m, &p, n(c[3]), n(c[4])) } else { core::pick_block(&mut m, &p, n(c[3]), n(c[4])) }
                (c[5].into(), unmask(&m))
            }
            "pick_state" => {
                let s = core::pick_state(&mask(c[1]), &mask(c[2]), n(c[3]), n(c[4]));
                (c[5].into(), match s { core::Picked::None => "none", core::Picked::Some => "some", core::Picked::All => "all" }.into())
            }
            "grid_cols" => (c[4].into(), core::grid_cols(n(c[1]), n(c[2]), n(c[3])).to_string()),
            "button_step" => (c[4].into(), core::button_step(n(c[1]), n(c[2]), dir(c[3])).to_string()),
            "button_press" => (c[3].into(), core::button_press(n(c[1]), n(c[2])).map_or("-1".into(), |i| i.to_string())),
            "progress_cells" => (c[3].into(), core::progress_cells(f(c[1]), n(c[2])).to_string()),
            "progress_halves" => (c[3].into(), core::progress_halves(f(c[1]), n(c[2])).to_string()),
            "progress_eighths" => (c[3].into(), core::progress_eighths(f(c[1]), n(c[2])).to_string()),
            "step_segments" => (c[3].into(), join(core::step_segments(n(c[1]), n(c[2])).iter().map(|(x, w)| format!("{x}:{w}")))),
            "step_halves" => (c[5].into(), core::step_halves(n(c[1]), n(c[2]), f(c[3]), n(c[4])).to_string()),
            "usage_status" => (c[2].into(), status(core::usage_status(f(c[1]))).into()),
            "ticks" => (c[2].into(), core::ticks(n(c[1])).to_string()),
            "ticks_in" => (c[2].into(), core::ticks_in(n(c[1])).to_string()),
            "spinner" => (c[2].into(), core::spinner(n(c[1])).into()),
            "size_class" => (c[2].into(), ["narrow", "medium", "wide"][core::size_class(n(c[1])) as usize].into()),
            "label_hex" => (arg(c[2]).into(), usize::try_from(c[1].parse::<i64>().unwrap()).map_or("", core::label_hex).into()),
            "label_name" => (arg(c[2]).into(), usize::try_from(c[1].parse::<i64>().unwrap()).map_or("", core::label_name).into()),
            "label_of" => (c[2].into(), core::label_of(arg(c[1])).map_or(-1, |i| i as i64).to_string()),
            "nearest_256" => {
                let v = u32::from_str_radix(&c[1][1..], 16).unwrap();
                (c[2].into(), core::nearest_256((v >> 16) as u8, (v >> 8) as u8, v as u8).to_string())
            }
            "shares" => {
                let (w, got) = (floats(c[2]), core::shares(&floats(c[1])));
                (if close(&w, &got) { "=" } else { c[2] }.into(), "=".into())
            }
            "ruler_step" => {
                let (w, got) = (f(c[3]), core::ruler_step(f(c[1]), f(c[2])));
                (if (w - got).abs() <= 1e-9 { "=".into() } else { c[3].into() }, "=".into())
            }
            "nudge_point" => {
                let mut p = points(c[1]);
                core::nudge_point(&mut p, n(c[2]), f(c[3]), f(c[4]), range(c[5]), range(c[6]));
                let flat = |v: &[(f64, f64)]| v.iter().flat_map(|q| [q.0, q.1]).collect::<Vec<_>>();
                (if close(&flat(&p), &flat(&points(c[7]))) { "=" } else { c[7] }.into(), "=".into())
            }
            other => panic!("cases.tsv:{}: unknown function {other}", no + 1),
        };
        checks += 1;
        if want != got { failures.push(format!("cases.tsv:{} {}: want [{want}] got [{got}]", no + 1, c[0])); }
    }
    assert!(failures.is_empty(), "{} of {checks} cases failed:\n{}", failures.len(), failures.join("\n"));
    let lines = text.lines().filter(|l| !l.is_empty() && !l.starts_with('#') && !l.starts_with("binding\t")).count();
    assert_eq!(checks, lines, "every case line runs");
}
