//! Selecting several items, picking diff lines, menus at a point and dialogs with choices (Quag 0.4.0).

use quag_theme::core::{self, SelectMods, Selection};
use quag_theme::elements::{ConfirmChoices, ConfirmDialog};
use quag_theme::molecules::{Menu, MenuItem};
use quag_theme::atoms::{self, DiffKind};
use ratatui::{buffer::Buffer, layout::Rect, widgets::Widget};

const SHIFT: SelectMods = SelectMods { toggle: false, range: true };
const CTRL: SelectMods = SelectMods { toggle: true, range: false };

#[test]
fn a_list_selects_like_a_file_manager() {
    let mut s = Selection::new(6);
    s.click(1, SelectMods::default());
    s.click(4, SHIFT);
    assert_eq!(s.items(), [1, 2, 3, 4]);
    s.click(2, CTRL);
    assert_eq!(s.items(), [1, 3, 4]);
    s.step(1, false);
    assert_eq!((s.items(), s.cursor()), (vec![3], 3), "↓ from the last click");
    s.step(-2, true);
    assert_eq!(s.items(), [1, 2, 3], "Shift ↑ from the anchor");
    s.all();
    assert_eq!(s.items().len(), 6);
    s.resize(3);
    assert_eq!((s.items(), s.cursor()), (vec![0, 1, 2], 1));
    s.clear();
    assert!(s.items().is_empty() && !s.is(0));
}

#[test]
fn diff_lines_are_picked_by_drag_and_by_hunk() {
    // a hunk header, then two changed lines, a context line, a changed line
    let pickable = [false, true, true, false, true];
    let mut picked = [false, true, true, false, true];
    core::pick_range(&mut picked, &pickable, 1, 4);
    assert_eq!(picked, [false; 5]);
    assert_eq!(core::pick_state(&picked, &pickable, 0, 4), core::Picked::None);
    core::pick_block(&mut picked, &pickable, 0, 4);
    assert_eq!(core::pick_state(&picked, &pickable, 0, 4), core::Picked::All);
    picked[2] = false;
    assert_eq!(core::pick_state(&picked, &pickable, 0, 4), core::Picked::Some);
}

fn text(buf: &Buffer, area: Rect) -> String {
    (area.y..area.bottom()).map(|y| (area.x..area.right()).map(|x| buf[(x, y)].symbol()).collect::<String>()).collect::<Vec<_>>().join("\n")
}

#[test]
fn a_menu_opens_at_the_point_and_stays_on_screen() {
    let items = [MenuItem { label: "Discard", key: "Del", danger: true }, MenuItem { label: "Ignore", key: "", danger: false }];
    let menu = Menu { title: "file", items: &items, selected: 0 };
    let screen = Rect::new(0, 0, 80, 24);
    let (w, h) = menu.size();
    assert_eq!(menu.area_at(screen, (10, 5)), Rect::new(10, 5, w, h));
    let far = menu.area_at(screen, (79, 23));
    assert!(far.right() <= 80 && far.bottom() <= 24 && far.x < 79, "flipped inside: {far:?}");
}

#[test]
fn a_dialog_offers_its_choices() {
    let dialog = ConfirmDialog { title: "Switch branch", question: "You have changes on main.", detail: "Where should they go?", confirm: "Switch", cancel: "Cancel", danger: false, focused: 0 };
    let d = ConfirmChoices { dialog, choices: &["Leave my changes on main", "Bring my changes to tides"], choice: 1 };
    let screen = Rect::new(0, 0, 80, 24);
    let area = d.area(screen);
    let plain = ConfirmDialog { title: "t", question: "You have changes on main.", detail: "Where should they go?", confirm: "Switch", cancel: "Cancel", danger: false, focused: 0 };
    assert_eq!(area.height, plain.area(screen).height + 3, "a line per choice and one before them");
    let mut buf = Buffer::empty(screen);
    d.render(area, &mut buf);
    let shown = text(&buf, area);
    assert!(shown.contains("( ) Leave my changes on main") && shown.contains("(●) Bring my changes to tides"), "{shown}");
}

#[test]
fn a_picked_diff_line_shows_its_mark() {
    let s = |l: ratatui::text::Line| l.spans.iter().map(|s| s.content.to_string()).collect::<String>();
    assert_eq!(s(atoms::diff_line_pick(DiffKind::Add, "x", Some(true))), "[✓] + x");
    assert_eq!(s(atoms::diff_line_pick(DiffKind::Del, "y", Some(false))), "[ ] − y");
    assert_eq!(s(atoms::diff_line_pick(DiffKind::Same, "z", None)), "      z");
}
