import { afterEach, describe, expect, it } from "vitest";
import { createSignal } from "solid-js";
import { render } from "solid-js/web";
import { consts, gridCols, gridMove, ImageTile, TileGrid, type TileSpec, visibleRows } from "../src";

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
  it("a preview shows while the picture loads, and stays if the picture breaks", () => {
    const root = mount(() => <><ImageTile alt="a" src="big.png" preview="tiny.jpg" /><ImageTile alt="b" src="big.png" preview="tiny.jpg" /></>);
    const [one, two] = [...root.querySelectorAll(".q-tile-pic")];
    const imgs = (el: Element) => [...el.querySelectorAll("img")];
    expect(imgs(one).map((i) => i.getAttribute("src"))).toEqual(["tiny.jpg", "big.png"]);
    expect(imgs(one)[0].getAttribute("aria-hidden")).toBe("true");
    imgs(one)[0].dispatchEvent(new Event("load"));
    expect(one.getAttribute("data-state")).toBe("preview");
    imgs(one)[1].dispatchEvent(new Event("load"));
    expect(one.getAttribute("data-state")).toBe("ready");
    // Picture first, preview late: stays ready.
    imgs(two)[1].dispatchEvent(new Event("load"));
    imgs(two)[0].dispatchEvent(new Event("load"));
    expect(two.getAttribute("data-state")).toBe("ready");
    const three = mount(() => <ImageTile alt="c" src="gone.png" preview="tiny.jpg" />).querySelector(".q-tile-pic")!;
    imgs(three)[0].dispatchEvent(new Event("load"));
    imgs(three)[1].dispatchEvent(new Event("error"));
    expect(three.getAttribute("data-state")).toBe("preview");
    expect(three.querySelector(".q-tile-alt")).toBeNull();
  });
  it("a new picture never shows the old one: fresh elements, back to loading", () => {
    const [src, setSrc] = createSignal("a.png");
    const [low, setLow] = createSignal("a-tiny.jpg");
    const root = mount(() => <ImageTile alt="x" src={src()} preview={low()} />);
    const pic = root.querySelector(".q-tile-pic")!;
    const before = [...pic.querySelectorAll("img")];
    before.forEach((i) => i.dispatchEvent(new Event("load")));
    expect(pic.getAttribute("data-state")).toBe("ready");
    setSrc("b.png"); setLow("b-tiny.jpg");
    const after = [...pic.querySelectorAll("img")];
    expect(pic.getAttribute("data-state")).toBe("loading");
    expect(after.map((i) => i.getAttribute("src"))).toEqual(["b-tiny.jpg", "b.png"]);
    expect(after.some((i) => before.includes(i))).toBe(false);
    before[1].dispatchEvent(new Event("load")); // a late event from the old picture changes nothing
    expect(pic.getAttribute("data-state")).toBe("loading");
  });
  it("disabled doesn't click", () => {
    let clicks = 0;
    const root = mount(() => <ImageTile alt="x" disabled onClick={() => clicks++} />);
    (root.querySelector(".q-tile") as HTMLElement).click();
    expect(clicks).toBe(0);
  });
});

describe("TileGrid windowing", () => {
  it("columns: as many as auto-fill fits", () => {
    expect(gridCols(1000, 140, 12)).toBe(6); // 6×140 + 5×12 = 900 ≤ 1000; 7 would need 1052
    expect(gridCols(1052, 140, 12)).toBe(7);
    expect(gridCols(100, 140, 12)).toBe(1); // narrower than one tile: one column
    expect(gridCols(0, 140, 12)).toBe(1);
  });
  it("rows in view plus overscan, clamped to the grid", () => {
    const o = { height: 600, rowStep: 200, rows: 50, overscan: 2 };
    expect(visibleRows({ ...o, top: 0 })).toEqual([0, 5]);
    expect(visibleRows({ ...o, top: 1000 })).toEqual([3, 10]);
    expect(visibleRows({ ...o, top: -300 })).toEqual([0, 4]); // grid still below the view's top
    expect(visibleRows({ ...o, top: 9800 })).toEqual([47, 50]);
    expect(visibleRows({ ...o, top: 99999 })).toEqual([50, 50]);
    expect(visibleRows({ ...o, top: 0, rowStep: 0 })).toEqual([0, 50]); // not measured: everything
  });
  it("before the layout is measured, only the first tiles are drawn", () => {
    const many: TileSpec[] = Array.from({ length: 300 }, (_, i) => ({ id: `t${i}`, alt: `${i}` }));
    const root = mount(() => <TileGrid tiles={many} />);
    expect(root.querySelectorAll("li[role=option]").length).toBe(consts.TILE_FIRST_PAINT);
    expect(root.querySelector("li[role=option]")?.getAttribute("aria-setsize")).toBe("300");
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
