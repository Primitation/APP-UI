import { createEffect, For } from "solid-js";
import { ImageTile, type ImageTileProps } from "../atoms";
import { TILE_MIN_PX } from "../constants";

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

/**
 * MOLECULE · pictures in rows: as many columns as fit (tiles at least `minTileWidth` px), long sets scroll.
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
  /** Columns as laid out right now: the tiles that share the first tile's row. */
  const cols = () => {
    const items = ref ? Array.from(ref.children) as HTMLElement[] : [];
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
  createEffect(() => {
    const i = props.selected;
    if (i === undefined || !ref) return;
    (ref.children[i] as HTMLElement | undefined)?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  });
  const id = (t: TileSpec) => `q-tile-${t.id}`;
  return (
    <ul ref={ref} class="q-tile-grid" role="listbox" tabIndex={0} aria-label={props.label}
      aria-activedescendant={props.selected !== undefined && props.tiles[props.selected] ? id(props.tiles[props.selected]) : undefined}
      style={{ "--q-tile-min": `${props.minTileWidth ?? TILE_MIN_PX}px` }} onKeyDown={onKey}>
      <For each={props.tiles}>
        {(t, i) => (
          <li id={id(t)} role="option" aria-selected={i() === props.selected}>
            <ImageTile {...t} selected={i() === props.selected} onClick={() => props.onSelect?.(i())}
              onDblClick={() => props.onActivate?.(i())} />
          </li>
        )}
      </For>
    </ul>
  );
}
