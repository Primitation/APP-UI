import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { render } from "solid-js/web";
import { createImageLoader, ImageTile, type ImageLoader, PictureViewer } from "../src";

/** A worker stand-in: records the jobs it gets; the test answers them. */
class FakeWorker {
  jobs: { id: number; url: string; width: number }[] = [];
  onmessage: ((e: MessageEvent) => void) | null = null;
  onerror: (() => void) | null = null;
  postMessage(job: { id: number; url: string; width: number }) { this.jobs.push(job); }
  answer(url: string, ok = true) {
    const j = this.jobs.find((x) => x.url === url)!;
    this.jobs = this.jobs.filter((x) => x !== j);
    const bitmap = ok ? ({ width: j.width, height: j.width, close() { (this as any).closed = true; } } as unknown as ImageBitmap) : null;
    this.onmessage?.({ data: { id: j.id, bitmap } } as MessageEvent);
    return bitmap;
  }
  terminate() {}
}

let saved: unknown;
beforeEach(() => {
  saved = (globalThis as any).createImageBitmap;
  (globalThis as any).createImageBitmap = () => Promise.reject(new Error("not used"));
  (globalThis as any).Worker ??= class {};
});
afterEach(() => { (globalThis as any).createImageBitmap = saved; document.body.innerHTML = ""; });

const setup = (inFlight = 2, cacheSize = 10) => {
  const w = new FakeWorker();
  const loader = createImageLoader({ worker: () => w as unknown as Worker, inFlight, cacheSize })!;
  return { w, loader };
};

describe("createImageLoader", () => {
  it("runs a few at once, newest first, and drops what nobody waits for", () => {
    const { w, loader } = setup(2);
    const got: string[] = [];
    const ask = (u: string) => loader.request(`https://x/${u}`, 100, (b) => got.push(`${u}:${b ? "ok" : "null"}`));
    ask("a"); ask("b");
    const cancelC = ask("c"); ask("d");
    expect(w.jobs.map((j) => j.url)).toEqual(["https://x/a", "https://x/b"]); // 2 at once
    cancelC(); // scrolled away before it started
    w.answer("https://x/a");
    expect(w.jobs.map((j) => j.url)).toEqual(["https://x/b", "https://x/d"]); // d (newest) next; c dropped
    w.answer("https://x/b"); w.answer("https://x/d");
    expect(got).toEqual(["a:ok", "b:ok", "d:ok"]);
  });
  it("asks once for the same picture, then answers from the cache; sizes round up", () => {
    const { w, loader } = setup();
    let n = 0;
    loader.request("https://x/a", 130, () => n++);
    loader.request("https://x/a", 140, () => n++);
    expect(w.jobs).toHaveLength(1);
    expect(w.jobs[0].width).toBe(160); // rounded up to the 32 px step
    w.answer("https://x/a");
    expect(n).toBe(2);
    loader.request("https://x/a", 150, () => n++);
    expect(n).toBe(3);
    expect(w.jobs).toHaveLength(0);
  });
  it("drops the least recently used bitmap past the cache size", () => {
    const { w, loader } = setup(5, 2);
    const bitmaps: ImageBitmap[] = [];
    for (const u of ["a", "b", "c"]) { loader.request(`https://x/${u}`, 64, () => {}); bitmaps.push(w.answer(`https://x/${u}`)!); }
    expect((bitmaps[0] as any).closed).toBe(true);
    expect((bitmaps[2] as any).closed).toBeUndefined();
  });
  it("a host the worker can't read: null now, and later pictures from it skip the worker", () => {
    const { w, loader } = setup();
    const got: (ImageBitmap | null)[] = [];
    loader.request("https://cdn/a", 64, (b) => got.push(b));
    w.answer("https://cdn/a", false);
    loader.request("https://cdn/b", 64, (b) => got.push(b));
    expect(got).toEqual([null, null]);
    expect(w.jobs).toHaveLength(0);
  });
});

describe("ImageTile with a loader", () => {
  const mount = (ui: () => any) => { const root = document.createElement("div"); document.body.append(root); render(ui, root); return root; };
  const fakeLoader = () => {
    const asks: { url: string; done: (b: ImageBitmap | null) => void; cancelled: boolean }[] = [];
    const loader: ImageLoader = { request(url, _w, done) { const a = { url, done, cancelled: false }; asks.push(a); return () => { a.cancelled = true; }; } };
    return { loader, asks };
  };
  it("draws the worker's bitmap into a canvas", () => {
    const drawn: unknown[] = [];
    const orig = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function () { return { drawImage: (b: unknown) => drawn.push(b) } as any; } as any;
    try {
      const { loader, asks } = fakeLoader();
      const root = mount(() => <ImageTile alt="Ahri" src="a.png" loader={loader} />);
      expect(asks.map((a) => a.url)).toEqual(["a.png"]);
      expect(root.querySelector(".q-tile-pic")!.getAttribute("data-state")).toBe("loading");
      const bmp = { width: 160, height: 224 } as ImageBitmap;
      asks[0].done(bmp);
      const canvas = root.querySelector("canvas")!;
      expect([canvas.width, canvas.height]).toEqual([160, 224]);
      expect(drawn).toEqual([bmp]);
      expect(canvas.getAttribute("aria-label")).toBe("Ahri");
      expect(root.querySelector(".q-tile-pic")!.getAttribute("data-state")).toBe("ready");
    } finally { HTMLCanvasElement.prototype.getContext = orig; }
  });
  it("falls back to a plain <img> when the worker can't, and cancels when the tile goes", () => {
    const { loader, asks } = fakeLoader();
    const root = document.createElement("div"); document.body.append(root);
    const dispose = render(() => <ImageTile alt="x" src="b.png" loader={loader} />, root);
    asks[0].done(null);
    expect(root.querySelector("canvas")).toBeNull();
    expect(root.querySelector("img")?.getAttribute("src")).toBe("b.png");
    const root2 = document.createElement("div"); document.body.append(root2);
    const dispose2 = render(() => <ImageTile alt="y" src="c.png" loader={loader} />, root2);
    dispose2();
    expect(asks[1].cancelled).toBe(true);
    dispose();
  });
});

describe("ImageTile − n + bar", () => {
  it("steps without selecting the tile; no less when there's nothing to take", () => {
    const got: string[] = [];
    const root = document.createElement("div"); document.body.append(root);
    render(() => <ImageTile alt="Ahri" count={2} onClick={() => got.push("click")} onMore={() => got.push("more")} onLess={() => got.push("less")} />, root);
    const [less, more] = Array.from(root.querySelectorAll<HTMLButtonElement>(".q-tile-step-btn"));
    more.click(); less.click();
    expect(got).toEqual(["more", "less"]);
    expect(root.querySelector(".q-tile-step-n")!.textContent).toBe("2");
    expect(more.getAttribute("aria-label")).toBe("One copy more: Ahri");
    const root2 = document.createElement("div"); document.body.append(root2);
    render(() => <ImageTile alt="x" onMore={() => {}} />, root2);
    expect(root2.querySelectorAll<HTMLButtonElement>(".q-tile-step-btn")[0].disabled).toBe(true);
    const root3 = document.createElement("div"); document.body.append(root3);
    render(() => <ImageTile alt="y" />, root3);
    expect(root3.querySelector(".q-tile-step")).toBeNull();
  });
});

describe("ImageTile special copies and sheen", () => {
  it("adds the special share to the badge and marks the tile", () => {
    const root = document.createElement("div");
    render(() => <ImageTile alt="Ahri" count={3} special={1} />, root);
    expect(root.querySelector(".q-tile-count")?.textContent).toBe("3 · 1✦");
    expect(root.querySelector(".q-tile")?.classList.contains("is-special")).toBe(true);
    const plain = document.createElement("div");
    render(() => <ImageTile alt="Ahri" count={3} />, plain);
    expect(plain.querySelector(".q-tile-count")?.textContent).toBe("3");
    expect(plain.querySelector(".q-tile")?.classList.contains("is-special")).toBe(false);
  });
  it("draws a sheen only when asked", () => {
    const a = document.createElement("div"), b = document.createElement("div");
    render(() => <ImageTile alt="x" sheen />, a);
    render(() => <ImageTile alt="y" />, b);
    expect(a.querySelector(".q-tile-sheen")).not.toBeNull();
    expect(b.querySelector(".q-tile-sheen")).toBeNull();
  });
});

describe("PictureViewer", () => {
  it("shows the picture over the page; a click or Esc closes it", () => {
    let closed = 0;
    const dispose = render(() => <PictureViewer open src="a.png" alt="Ahri" ratio="63 / 88" onClose={() => closed++} />, document.createElement("div"));
    const img = document.querySelector(".q-viewer img") as HTMLImageElement;
    expect(img?.getAttribute("src")).toBe("a.png");
    expect(document.querySelector(".q-viewer-pic.is-fit")).not.toBeNull();
    (document.querySelector(".q-viewer") as HTMLElement).click();
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    expect(closed).toBe(2);
    dispose();
    expect(document.querySelector(".q-viewer")).toBeNull();
  });
  it("a click on a zoomable tile's picture zooms, not selects", () => {
    let zoom = 0, pick = 0;
    const root = document.body.appendChild(document.createElement("div"));
    const dispose = render(() => <ImageTile alt="x" onZoom={() => zoom++} onClick={() => pick++} />, root);
    (root.querySelector(".q-tile-pic") as HTMLElement).click();
    expect([zoom, pick]).toEqual([1, 0]);
    expect(root.querySelector(".q-tile.is-zoomable")).not.toBeNull();
    dispose(); root.remove();
  });
});
