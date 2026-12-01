import { createEffect, createMemo, createSignal, For, on, onCleanup, onMount, Show } from "solid-js";
import { ImageTile, type ImageTileProps } from "../atoms";
import { TILE_FIRST_PAINT, TILE_MIN_PX, TILE_OVERSCAN_ROWS } from "../constants";
import { isTouch } from "../media";

export type GridKey = "ArrowUp" | "ArrowDown" | "ArrowLeft" | "ArrowRight";

/**
 * Where an arrow key moves the selection in a grid of `n` tiles laid out in `cols` columns.
 * ← → step through the tiles in reading order; ↑ ↓ jump a row; ↓ on the row above a short last row lands on the
 * last tile. Never leaves the grid. (Same rules as the Rust `molecules::grid_move`.)
 */
export function gridMove(i: number, key: GridKey, cols: number, n: number): number {
  if (n <= 0) return 0;
  i = Math.min(Math.max(i, 0), n - 1);
  cols = Math.max(1, cols);
  switch (key) {
    case "ArrowLeft": return Math.max(0, i - 1);
    case "ArrowRight": return Math.min(n - 1, i + 1);
    case "ArrowUp": return i >= cols ? i - cols : i;
    case "ArrowDown":
      if (i + cols < n) return i + cols;
      return Math.floor(i / cols) < Math.floor((n - 1) / cols) ? n - 1 : i;
  }
}

export interface TileSpec extends Omit<ImageTileProps, "selected" | "onClick" | "onDblClick"> {
  id: string;
}

/** How many columns `repeat(auto-fill, minmax(min, 1fr))` makes in `width` px with `gap` between them (as the CSS does). */
export function gridCols(width: number, minTile: number, gap: number): number {
  if (width <= 0 || minTile <= 0) return 1;
  return Math.max(1, Math.floor((width + gap) / (Math.min(minTile, width) + gap)));
}

/**
 * The rows to keep in the page, as [first, end): those in view plus `overscan` rows above and below.
 * `top` is how far the view has scrolled past the grid's first row (negative while the grid is still below it).
 */
export function visibleRows(o: { top: number; height: number; rowStep: number; rows: number; overscan: number }): [number, number] {
  if (o.rowStep <= 0 || o.rows <= 0) return [0, Math.max(0, o.rows)];
  const end = Math.min(o.rows, Math.max(0, Math.ceil((o.top + o.height) / o.rowStep) + o.overscan));
  const first = Math.min(end, Math.max(0, Math.floor(o.top / o.rowStep) - o.overscan));
  return [first, end];
}

/** The element that scrolls the grid: itself or the nearest ancestor that actually scrolls. */
function scrollerOf(el: HTMLElement): HTMLElement {
  let fallback: HTMLElement | undefined;
  for (let e: HTMLElement | null = el; e; e = e.parentElement) {
    const o = getComputedStyle(e).overflowY;
    if (o === "auto" || o === "scroll" || o === "overlay") {
      if (e.scrollHeight > e.clientHeight + 1) return e;
      fallback ??= e === el ? undefined : e;
    }
  }
  return fallback ?? (document.scrollingElement as HTMLElement) ?? document.documentElement;
}

interface Geometry { cols: number; rowStep: number; rowH: number; gridTop: number; scroller?: HTMLElement }

/**
 * MOLECULE · pictures in rows: as many columns as fit (tiles at least `minTileWidth` px), long sets scroll.
 * Only the rows in view (plus a few) are in the page, so a set of hundreds scrolls as lightly as a dozen; spacers
 * keep the scroll height. Tiles of one grid share one height (same picture shape, caption and sub lines).
 * ↑↓←→ move in 2-D, Enter opens; it marks those keys handled. Selection is kept in view.
 * The app owns which tile is selected; empty and loading states belong to the element that uses it.
 */
export function TileGrid(props: {
  tiles: TileSpec[];
  selected?: number;
  onSelect?: (i: number) => void;
  onActivate?: (i: number) => void;
  minTileWidth?: number;
  label?: string;
}) {
  let ref: HTMLUListElement | undefined;
  const [geo, setGeo] = createSignal<Geometry>({ cols: 1, rowStep: 0, rowH: 0, gridTop: 0 });
  const [view, setView] = createSignal({ top: 0, height: 0 });
  const measured = () => geo().rowStep > 0;

  const measure = () => {
    if (!ref) return;
    const cs = getComputedStyle(ref);
    const px = (v: string) => parseFloat(v) || 0;
    const gapX = px(cs.columnGap), gapY = px(cs.rowGap), padT = px(cs.paddingTop);
    const width = ref.clientWidth - px(cs.paddingLeft) - px(cs.paddingRight);
    const items = ref.querySelectorAll<HTMLElement>(":scope > li[role=option]");
    let rowH = 0;
    items.forEach((li) => { rowH = Math.max(rowH, li.offsetHeight); });
    const sc = scrollerOf(ref);
    const gridTop = sc === ref ? padT : ref.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop + padT;
    const cols = gridCols(width, props.minTileWidth ?? TILE_MIN_PX, gapX);
    setGeo({ cols, rowStep: rowH > 0 ? rowH + gapY : 0, rowH, gridTop, scroller: sc });
    setView({ top: sc.scrollTop - gridTop, height: sc.clientHeight });
  };
  let frame = 0;
  const soon = () => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; measure(); }); };
  // Scrolling only moves the window of rows; sizes are measured again when something resizes.
  const onScroll = (e: Event) => {
    const g = geo(), sc = g.scroller;
    if (!sc || (e.target !== sc && !(e.target === document && sc === document.scrollingElement))) return;
    setView({ top: sc.scrollTop - g.gridTop, height: sc.clientHeight });
  };
  onMount(() => {
    document.addEventListener("scroll", onScroll, { capture: true, passive: true });
    const ro = typeof ResizeObserver === "undefined" ? undefined : new ResizeObserver(soon);
    if (ro && ref) { ro.observe(ref); if (ref.parentElement) ro.observe(ref.parentElement); }
    soon();
    onCleanup(() => { document.removeEventListener("scroll", onScroll, { capture: true }); ro?.disconnect(); cancelAnimationFrame(frame); });
  });
  // A new set of tiles: measure again once it's drawn.
  createEffect(on(() => props.tiles.length, soon, { defer: true }));

  const range = createMemo<[number, number]>(() => {
    const g = geo(), v = view(), n = props.tiles.length;
    // Not measured yet (or no layout at all): the first tiles, enough to fill a screen and be measured.
    if (!measured()) return [0, Math.min(n, TILE_FIRST_PAINT)];
    const [first, end] = visibleRows({ top: v.top, height: v.height, rowStep: g.rowStep, rows: Math.ceil(n / g.cols), overscan: TILE_OVERSCAN_ROWS });
    return [first * g.cols, Math.min(n, end * g.cols)];
  }, [0, 0], { equals: (a, b) => a[0] === b[0] && a[1] === b[1] });
  const shown = createMemo(() => props.tiles.slice(range()[0], range()[1]));
  /** Spacer heights standing in for the rows above and below the ones in the page. */
  const above = () => (measured() ? (range()[0] / geo().cols) * geo().rowStep : 0);
  const below = () => (measured() ? Math.ceil((props.tiles.length - range()[1]) / geo().cols) * geo().rowStep : 0);

  /** Columns as laid out right now. Without a measured layout: the tiles that share the first tile's row. */
  const cols = () => {
    if (measured()) return geo().cols;
    const items = ref ? (Array.from(ref.querySelectorAll(":scope > li[role=option]")) as HTMLElement[]) : [];
    if (!items.length) return 1;
    const top = items[0].offsetTop;
    const n = items.findIndex((el) => el.offsetTop !== top);
    return n === -1 ? items.length : Math.max(1, n);
  };
  const onKey = (e: KeyboardEvent) => {
    const n = props.tiles.length, i = props.selected ?? -1;
    if (e.key === "Enter") { if (i >= 0 && i < n) props.onActivate?.(i); else return; }
    else if (e.key === "ArrowUp" || e.key === "ArrowDown" || e.key === "ArrowLeft" || e.key === "ArrowRight") {
      if (!n) return;
      props.onSelect?.(i < 0 ? 0 : gridMove(i, e.key, cols(), n));
    } else return;
    e.preventDefault();
  };
  // Keep the selected tile in view: scroll to its row (it may not be in the page yet).
  createEffect(on(() => props.selected, (i) => {
    if (i === undefined || !ref) return;
    const g = geo(), sc = g.scroller;
    if (!measured() || !sc) {
      const li = ref.querySelector<HTMLElement>(`:scope > li[data-index="${i}"]`);
      li?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
      return;
    }
    const y = g.gridTop + Math.floor(i / g.cols) * g.rowStep;
    if (y < sc.scrollTop) sc.scrollTop = y;
    else if (y + g.rowH > sc.scrollTop + sc.clientHeight) sc.scrollTop = y + g.rowH - sc.clientHeight;
  }, { defer: true }));

  const id = (t: TileSpec) => `q-tile-${t.id}`;
  return (
    <ul ref={ref} class="q-tile-grid" role="listbox" tabIndex={0} aria-label={props.label}
      aria-activedescendant={props.selected !== undefined && props.tiles[props.selected] ? id(props.tiles[props.selected]) : undefined}
      style={{ "--q-tile-min": `${props.minTileWidth ?? TILE_MIN_PX}px` }} onKeyDown={onKey}>
      <Show when={above() > 0}><li class="q-tile-spacer" role="presentation" style={{ height: `${above() - geo().rowStep + geo().rowH}px` }} /></Show>
      <For each={shown()}>
        {(t, k) => {
          const i = () => range()[0] + k();
          return (
            <li id={id(t)} role="option" data-index={i()} aria-selected={i() === props.selected} aria-posinset={i() + 1} aria-setsize={props.tiles.length}>
              <ImageTile {...t} selected={i() === props.selected}
                // Touch screens have no double-click: tapping the selected tile again opens it.
                onClick={() => (isTouch() && i() === props.selected ? props.onActivate?.(i()) : props.onSelect?.(i()))}
                onDblClick={() => props.onActivate?.(i())} />
            </li>
          );
        }}
      </For>
      <Show when={below() > 0}><li class="q-tile-spacer" role="presentation" style={{ height: `${below() - geo().rowStep + geo().rowH}px` }} /></Show>
    </ul>
  );
}
