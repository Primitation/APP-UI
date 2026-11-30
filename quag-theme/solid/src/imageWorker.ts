/**
 * The image worker (see imageLoader.ts): fetches a picture, decodes it and scales it to the width asked for, all off
 * the page's thread, then hands the finished bitmap over (transferred, not copied). Any failure answers `null`.
 */
interface Job { id: number; url: string; width: number }
interface WorkerScope {
  onmessage: ((e: MessageEvent<Job>) => void) | null;
  postMessage(msg: unknown, transfer?: Transferable[]): void;
}
const scope = self as unknown as WorkerScope;

scope.onmessage = async (e) => {
  const { id, url, width } = e.data;
  try {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const blob = await r.blob();
    const bitmap = await createImageBitmap(blob, { resizeWidth: width, resizeQuality: "high" });
    scope.postMessage({ id, bitmap }, [bitmap]);
  } catch {
    scope.postMessage({ id, bitmap: null });
  }
};
