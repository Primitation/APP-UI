/** Selection: several items of a list (click, Ctrl-click, Shift-click, Shift ↑ ↓, Ctrl A), lines of a diff picked
 *  by click, drag or hunk, and where a menu opened at a point goes. The same rules as the C core
 *  (`quag_select_*`, `quag_pick_*`, `quag_menu_place`), held to them by core/cases.tsv. */
import { createSignal } from "solid-js";

/** How a click selects: Ctrl / Cmd toggles, Shift takes the range from the anchor (both: adds the range). */
export interface SelectMods { toggle?: boolean; range?: boolean }

const fill = (sel: boolean[], lo: number, hi: number, v: boolean) => {
  if (lo > hi) [lo, hi] = [hi, lo];
  for (let k = Math.max(0, lo); k <= hi && k < sel.length; k++) sel[k] = v;
};

/** A click on item `i`. Returns the new selection and anchor (null: none). */
export function selectClick(sel: readonly boolean[], anchor: number | null, i: number, mods: SelectMods = {}): [boolean[], number | null] {
  const s = [...sel], n = s.length;
  if (i < 0 || i >= n) return [s, anchor];
  if (mods.range && anchor !== null && anchor >= 0 && anchor < n) {
    if (!mods.toggle) fill(s, 0, n - 1, false);
    fill(s, anchor, i, true);
    return [s, anchor];
  }
  if (mods.toggle) { s[i] = !s[i]; return [s, i]; }
  fill(s, 0, n - 1, false);
  s[i] = true;
  return [s, i];
}

/** ↑ ↓ by `delta` from `cursor`; with `extend` (Shift) the selection runs from the anchor. Returns it and the new
 *  cursor (without `extend`, the new anchor too). */
export function selectMove(sel: readonly boolean[], anchor: number | null, cursor: number, delta: number, extend: boolean): [boolean[], number] {
  const s = [...sel], n = s.length;
  if (n === 0) return [s, 0];
  const c = Math.max(0, Math.min(n - 1, Math.min(cursor, n - 1) + delta));
  fill(s, 0, n - 1, false);
  if (extend && anchor !== null && anchor >= 0 && anchor < n) fill(s, anchor, c, true);
  else s[c] = true;
  return [s, c];
}

/** Ctrl A. */
export const selectAll = (sel: readonly boolean[]): boolean[] => sel.map(() => true);

const span = (n: number, from: number, to: number): [number, number] => {
  const a = Math.min(from, n - 1), b = Math.min(to, n - 1);
  return a < b ? [a, b] : [b, a];
};

/** A click or a drag over diff lines from `from` to `to`: every pickable line between them takes the opposite of
 *  `from`'s state (when `from` can't be picked, the first pickable line of the range decides). A drag applies it
 *  to the state it started from, each time the pointer moves. */
export function pickRange(picked: readonly boolean[], pickable: readonly boolean[], from: number, to: number): boolean[] {
  const p = [...picked], n = Math.min(picked.length, pickable.length);
  if (n === 0) return p;
  const [lo, hi] = span(n, from, to);
  let decide = Math.min(from, n - 1);
  if (!pickable[decide]) {
    decide = -1;
    for (let k = lo; k <= hi; k++) if (pickable[k]) { decide = k; break; }
    if (decide < 0) return p;
  }
  const v = !p[decide];
  for (let k = lo; k <= hi; k++) if (pickable[k]) p[k] = v;
  return p;
}

/** How much of `from`..`to` is picked, for a checkbox. */
export type PickState = "none" | "some" | "all";
export function pickState(picked: readonly boolean[], pickable: readonly boolean[], from: number, to: number): PickState {
  const n = Math.min(picked.length, pickable.length);
  if (n === 0) return "none";
  const [lo, hi] = span(n, from, to);
  let on = 0, all = 0;
  for (let k = lo; k <= hi; k++) if (pickable[k]) { all++; if (picked[k]) on++; }
  return on === 0 ? "none" : on === all ? "all" : "some";
}

/** A hunk's handle: its pickable lines all picked → none; else all. */
export function pickBlock(picked: readonly boolean[], pickable: readonly boolean[], from: number, to: number): boolean[] {
  const p = [...picked], n = Math.min(picked.length, pickable.length);
  if (n === 0) return p;
  const v = pickState(p, pickable, from, to) !== "all";
  const [lo, hi] = span(n, from, to);
  for (let k = lo; k <= hi; k++) if (pickable[k]) p[k] = v;
  return p;
}

const place1 = (at: number, size: number, room: number) =>
  at + size <= room ? at : at - size >= 0 ? at - size : Math.max(0, room - size);

/** Where a menu opened at (x, y) goes (right-click, or the Menu key under the item): right of and below the point,
 *  flipped when it doesn't fit, inside the screen. Returns its top-left corner. */
export function menuPlace(x: number, y: number, w: number, h: number, screenW: number, screenH: number): [number, number] {
  return [place1(Math.max(0, x), w, screenW), place1(Math.max(0, y), h, screenH)];
}

/** The mods of a mouse or key event: Ctrl or Cmd toggles, Shift ranges. */
export const modsOf = (e: { ctrlKey: boolean; metaKey: boolean; shiftKey: boolean }): SelectMods =>
  ({ toggle: e.ctrlKey || e.metaKey, range: e.shiftKey });

/** The selection of a list that can hold several items, for a component: `click(i, e)` on a row's click,
 *  `key(e)` in the list's keydown (↑ ↓, Shift ↑ ↓, Ctrl A; true when it used the key), `is(i)` to draw a row
 *  selected. Call `resize(n)` when the items change (it keeps what it can). */
export function createSelection(n = 0) {
  const [sel, setSel] = createSignal<boolean[]>(Array(n).fill(false));
  const [anchor, setAnchor] = createSignal<number | null>(null);
  const [cursor, setCursor] = createSignal(0);
  const resize = (m: number) => {
    if (m === sel().length) return;
    setSel(Array.from({ length: m }, (_, i) => sel()[i] ?? false));
    setCursor(Math.min(cursor(), Math.max(0, m - 1)));
    if (anchor() !== null && anchor()! >= m) setAnchor(null);
  };
  const click = (i: number, e?: { ctrlKey: boolean; metaKey: boolean; shiftKey: boolean }) => {
    const [s, a] = selectClick(sel(), anchor(), i, e ? modsOf(e) : {});
    setSel(s); setAnchor(a);
    if (i >= 0 && i < s.length) setCursor(i);
  };
  const step = (delta: number, extend = false) => {
    const a = anchor() ?? cursor();
    const [s, c] = selectMove(sel(), a, cursor(), delta, extend);
    setSel(s); setCursor(c); setAnchor(extend ? a : c);
  };
  const key = (e: KeyboardEvent): boolean => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { step(e.key === "ArrowDown" ? 1 : -1, e.shiftKey); return true; }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a") { setSel(selectAll(sel())); return true; }
    return false;
  };
  return {
    resize, click, step, key,
    all: () => setSel(selectAll(sel())),
    clear: () => setSel(sel().map(() => false)),
    /** Only item `i` (a row chosen another way: search, a new file). */
    only: (i: number) => click(i),
    is: (i: number) => sel()[i] ?? false,
    cursor,
    /** The selected items, in order. */
    items: () => sel().flatMap((s, i) => (s ? [i] : [])),
  };
}
export type Selection = ReturnType<typeof createSelection>;

/** Picking diff lines with the pointer, for a component: `down(i)` on a line's gutter (pointerdown) starts a click
 *  or a drag, `enter(i)` while the button is held extends it, the drag ends when the button comes up anywhere.
 *  `hunk(from, to)` is a hunk handle's click. `pickable` says which lines can be picked. */
export function createLinePicks(get: () => boolean[], set: (p: boolean[]) => void, pickable: () => boolean[]) {
  let start: { from: number; base: boolean[] } | null = null;
  const up = () => { start = null; document.removeEventListener("pointerup", up); };
  return {
    down: (i: number) => {
      start = { from: i, base: get() };
      set(pickRange(start.base, pickable(), i, i));
      document.addEventListener("pointerup", up);
    },
    enter: (i: number) => { if (start) set(pickRange(start.base, pickable(), start.from, i)); },
    hunk: (from: number, to: number) => set(pickBlock(get(), pickable(), from, to)),
    state: (from: number, to: number) => pickState(get(), pickable(), from, to),
  };
}
