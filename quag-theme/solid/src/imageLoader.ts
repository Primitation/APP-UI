/**
 * Pictures decoded off the page's thread: a worker fetches, decodes and scales each picture to the size it's shown
 * at, and the page only draws the finished bitmap. Long grids scroll without stalling on pictures.
 *
 *   const loader = createImageLoader();            // once per app; undefined where workers can't do it
 *   <ImageTile src={url} loader={loader} … />       // or TileGrid tiles with `loader`
 *
 * Newest requests go first (the tiles you're looking at), requests nobody waits for any more are dropped, a few run
 * at once, and finished bitmaps are kept (least recently used dropped first). A picture the worker can't get (e.g. a
 * host that refuses cross-origin reads) answers `null`; the tile then shows it with a plain <img>, and later pictures
 * from that host skip the worker.
 */
import { IMAGE_CACHE_BITMAPS, IMAGE_IN_FLIGHT, IMAGE_WIDTH_STEP } from "./constants";

export interface ImageLoader {
  /** Asks for `url` at `width` device pixels; `done` gets the bitmap, or null (show it another way). Returns a cancel. */
  request(url: string, width: number, done: (bitmap: ImageBitmap | null) => void): () => void;
}

interface Job { key: string; url: string; width: number; waiters: Set<(b: ImageBitmap | null) => void> }

const originOf = (url: string) => { try { return new URL(url, location.href).origin; } catch { return url; } };

export function createImageLoader(opts: { worker?: () => Worker; inFlight?: number; cacheSize?: number } = {}): ImageLoader | undefined {
  if (typeof Worker === "undefined" || typeof createImageBitmap === "undefined") return undefined;
  let worker: Worker;
  try { worker = opts.worker?.() ?? new Worker(new URL("./imageWorker.ts", import.meta.url), { type: "module" }); }
  catch { return undefined; }
  const max = opts.inFlight ?? IMAGE_IN_FLIGHT, cacheSize = opts.cacheSize ?? IMAGE_CACHE_BITMAPS;
  const cache = new Map<string, ImageBitmap>(); // insertion order: least recently used first
  const jobs = new Map<string, Job>(); // waiting or running
  const queue: Job[] = []; // newest last, taken from the end
  const running = new Map<number, Job>();
  const refused = new Set<string>();
  let nextId = 1, broken = false;

  const finish = (j: Job, b: ImageBitmap | null) => { jobs.delete(j.key); for (const w of j.waiters) w(b); };
  const pump = () => {
    while (!broken && running.size < max && queue.length) {
      const j = queue.pop()!;
      if (!j.waiters.size) { jobs.delete(j.key); continue; } // nobody waits any more (scrolled away)
      const id = nextId++;
      running.set(id, j);
      worker.postMessage({ id, url: j.url, width: j.width });
    }
  };
  worker.onmessage = (e: MessageEvent<{ id: number; bitmap: ImageBitmap | null }>) => {
    const j = running.get(e.data.id);
    running.delete(e.data.id);
    if (j) {
      const b = e.data.bitmap;
      if (b) {
        cache.set(j.key, b);
        while (cache.size > cacheSize) { const [k, old] = cache.entries().next().value!; cache.delete(k); old.close(); }
      } else refused.add(originOf(j.url));
      finish(j, b);
    }
    pump();
  };
  worker.onerror = () => {
    broken = true;
    for (const j of [...running.values(), ...queue]) finish(j, null);
    running.clear(); queue.length = 0;
  };

  return {
    request(url, width, done) {
      if (broken || refused.has(originOf(url))) { done(null); return () => {}; }
      const w = Math.max(IMAGE_WIDTH_STEP, Math.ceil(width / IMAGE_WIDTH_STEP) * IMAGE_WIDTH_STEP);
      const key = `${w}|${url}`;
      const hit = cache.get(key);
      if (hit) { cache.delete(key); cache.set(key, hit); done(hit); return () => {}; }
      let j = jobs.get(key);
      if (!j) { j = { key, url, width: w, waiters: new Set() }; jobs.set(key, j); queue.push(j); }
      else { const at = queue.indexOf(j); if (at >= 0) { queue.splice(at, 1); queue.push(j); } } // asked again: newest
      const job = j;
      job.waiters.add(done);
      pump();
      return () => { job.waiters.delete(done); };
    },
  };
}
