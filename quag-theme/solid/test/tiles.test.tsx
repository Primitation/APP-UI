import { afterEach, describe, expect, it } from "vitest";
import { createSignal } from "solid-js";
import { render } from "solid-js/web";
import { gridMove, ImageTile, TileGrid, type TileSpec } from "../src";

let dispose: (() => void) | undefined;
afterEach(() => { dispose?.(); dispose = undefined; document.body.innerHTML = ""; });
const mount = (ui: () => any) => {
  const root = document.createElement("div");
  document.body.append(root);
  dispose = render(ui, root);
  return root;
};
const press = (key: string, target: EventTarget) => {
  const e = new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true });
  target.dispatchEvent(e);
  return e;
};

describe("gridMove (same rules as Rust grid_move)", () => {
  // 10 tiles, 4 columns:  0 1 2 3 / 4 5 6 7 / 8 9
  it("stays in the grid", () => {
    expect(gridMove(0, "ArrowLeft", 4, 10)).toBe(0);
    expect(gridMove(3, "ArrowRight", 4, 10)).toBe(4);
    expect(gridMove(9, "ArrowRight", 4, 10)).toBe(9);
    expect(gridMove(5, "ArrowUp", 4, 10)).toBe(1);
    expect(gridMove(1, "ArrowUp", 4, 10)).toBe(1);
    expect(gridMove(1, "ArrowDown", 4, 10)).toBe(5);
    expect(gridMove(6, "ArrowDown", 4, 10)).toBe(9);
    expect(gridMove(9, "ArrowDown", 4, 10)).toBe(9);
    expect(gridMove(0, "ArrowDown", 4, 0)).toBe(0);
    expect(gridMove(2, "ArrowDown", 0, 5)).toBe(3);
  });
});

describe("ImageTile", () => {
  it("count: 0 hides, over 99 shows 99+", () => {
    const root = mount(() => <><ImageTile alt="a" count={0} /><ImageTile alt="b" count={128} /></>);
    const counts = root.querySelectorAll(".q-tile-count");
    expect(counts.length).toBe(1);
    expect(counts[0].textContent).toBe("99+");
  });
  it("no picture: the alt text shows; states are classes", () => {
    const root = mount(() => <ImageTile alt="Ahri - Alluring" caption="Ahri" selected muted />);
    expect(root.querySelector(".q-tile-alt")?.textContent).toBe("Ahri - Alluring");
    expect(root.querySelector("img")).toBeNull();
    const tile = root.querySelector(".q-tile")!;
    expect(tile.classList.contains("is-selected") && tile.classList.contains("is-muted")).toBe(true);
  });
  it("a picture loads (shimmer first) and a broken one falls back to alt", () => {
    const root = mount(() => <ImageTile alt="x" src="pic.png" />);
    const pic = root.querySelector(".q-tile-pic")!;
    expect(pic.getAttribute("data-state")).toBe("loading");
    root.querySelector("img")!.dispatchEvent(new Event("error"));
    expect(pic.getAttribute("data-state")).toBe("missing");
    expect(root.querySelector(".q-tile-alt")?.textContent).toBe("x");
  });
  it("disabled doesn't click", () => {
    let clicks = 0;
    const root = mount(() => <ImageTile alt="x" disabled onClick={() => clicks++} />);
    (root.querySelector(".q-tile") as HTMLElement).click();
    expect(clicks).toBe(0);
  });
});

describe("TileGrid", () => {
  const tiles: TileSpec[] = ["a", "b", "c"].map((n) => ({ id: n, alt: n, caption: n }));
  it("arrows move, Enter opens, and both are marked handled", () => {
    let opened = -1;
    const [sel, setSel] = createSignal<number | undefined>(undefined);
    const root = mount(() => <TileGrid tiles={tiles} selected={sel()} onSelect={setSel} onActivate={(i) => (opened = i)} />);
    const grid = root.querySelector(".q-tile-grid")!;
    expect(press("ArrowRight", grid).defaultPrevented).toBe(true);
    expect(sel()).toBe(0); // nothing selected yet → the first tile
    press("ArrowRight", grid);
    expect(sel()).toBe(1);
    expect(grid.getAttribute("aria-activedescendant")).toBe("q-tile-b");
    expect(press("Enter", grid).defaultPrevented).toBe(true);
    expect(opened).toBe(1);
    expect(press("Tab", grid).defaultPrevented).toBe(false);
    expect(press("x", grid).defaultPrevented).toBe(false);
  });
  it("empty grid takes no keys", () => {
    const root = mount(() => <TileGrid tiles={[]} />);
    const grid = root.querySelector(".q-tile-grid")!;
    expect(press("ArrowDown", grid).defaultPrevented).toBe(false);
    expect(press("Enter", grid).defaultPrevented).toBe(false);
  });
  it("click selects, double click opens", () => {
    let opened = -1, picked = -1;
    const root = mount(() => <TileGrid tiles={tiles} onSelect={(i) => (picked = i)} onActivate={(i) => (opened = i)} />);
    const t = root.querySelectorAll(".q-tile")[2] as HTMLElement;
    t.click();
    t.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
    expect([picked, opened]).toEqual([2, 2]);
  });
});
