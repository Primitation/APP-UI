import { createEffect, createSignal, on, onCleanup, onMount, Show } from "solid-js";
import { BADGE_MAX, SPECIAL_MARK, TILE_MIN_PX, TILE_RATIO } from "../constants";
import type { ImageLoader } from "../imageLoader";

export interface ImageTileProps {
  /** The picture. Missing or broken → the `alt` text in the picture zone (or the preview, if it loaded). */
  src?: string;
  /**
   * A small, low-quality copy of `src` (a mipmap level, e.g. 40 px wide): shown as soon as it arrives, under `src`,
   * which fades in over it once loaded. Big pictures and long grids feel instant.
   */
  preview?: string;
  /**
   * Decode `src` off the page's thread (`createImageLoader`): a worker fetches, decodes and scales it to the tile's
   * size, and the tile draws the finished bitmap. If the loader can't, the tile uses a plain <img>.
   */
  loader?: ImageLoader;
  alt: string;
  caption?: string;
  /** Second line, muted: number, rarity, date… */
  sub?: string;
  /** Badge in the corner (0 hides it, over BADGE_MAX shows `99+`). */
  count?: number;
  /**
   * How many of `count` are special (e.g. foil copies): the badge adds them, marked ("3 · 1✦"), and the tile gets a
   * Gill edge. 0 or missing: nothing special.
   */
  special?: number;
  /** A light, still sheen over the picture: e.g. a foil card shown big. */
  sheen?: boolean;
  /** A click on the picture shows it bigger (zoom-in pointer): open a `PictureViewer`. */
  onZoom?: () => void;
  /** CSS aspect-ratio of the picture, e.g. "63 / 88" for a playing card. */
  ratio?: string;
  selected?: boolean;
  /** Faded picture and text: e.g. a card you don't own. */
  muted?: boolean;
  disabled?: boolean;
  onClick?: () => void;
  onDblClick?: () => void;
  /**
   * One more / one less without the keyboard: a small `− n +` bar over the bottom of the picture, shown while the
   * pointer is on the tile (or it has focus, or it's selected on a touch screen). Leave `onLess` out when there's
   * nothing to take away. `stepLabel` names what is counted, for screen readers ("copy").
   */
  onMore?: () => void;
  onLess?: () => void;
  stepLabel?: string;
  /** The number in the bar when it isn't `count` (e.g. the badge counts every copy, the bar only foil ones). */
  stepCount?: number;
}

/**
 * ATOM · one picture with its caption: a playing card, a cover, a thumbnail.
 * States: loading (shimmer until the picture arrives), preview (the low-quality copy while the picture loads),
 * missing (alt text), normal, hover, selected (Quag border),
 * keyboard focus (outline, from its grid), muted, disabled. With `onMore`/`onLess`: a − n + bar on hover.
 */
export function ImageTile(props: ImageTileProps) {
  const [pic, setPic] = createSignal<"loading" | "preview" | "ready" | "missing">(props.src ? "loading" : "missing");
  createEffect(on(() => props.src, (s) => setPic(s ? "loading" : "missing"), { defer: true }));
  // A broken picture over a good preview: keep the preview.
  const broken = () => setPic((p) => (p === "preview" ? "preview" : "missing"));
  const special = () => props.special ?? 0;
  const cls = () =>
    `q-tile${props.selected ? " is-selected" : ""}${special() > 0 ? " is-special" : ""}${props.onZoom ? " is-zoomable" : ""}${props.muted ? " is-muted" : ""}${props.disabled ? " is-disabled" : ""}`;
  const count = () => props.count ?? 0;
  const capped = (n: number) => (n > BADGE_MAX ? `${BADGE_MAX}+` : String(n));
  return (
    <div class={cls()} aria-disabled={props.disabled || undefined} onClick={() => !props.disabled && props.onClick?.()}
      onDblClick={() => !props.disabled && props.onDblClick?.()}>
      <div class="q-tile-pic" data-state={pic()} style={{ "aspect-ratio": props.ratio ?? TILE_RATIO }}
        onClick={(e) => { if (props.onZoom && !props.disabled) { e.stopPropagation(); props.onZoom(); } }}>
        <Show when={props.src && pic() !== "missing"} fallback={<span class="q-tile-alt">{props.alt}</span>}>
          {/* New elements for each picture: a browser keeps showing an <img>'s old picture (and may still report its
              load) after its src changes, so the last card would show until the next one arrived. */}
          <Show when={props.src} keyed>
            {(src) => (
              <>
                <Show when={props.preview}>
                  <img class="q-tile-preview" src={props.preview} alt="" aria-hidden="true" loading="lazy" decoding="async" draggable={false}
                    onLoad={() => src === props.src && setPic((p) => (p === "loading" ? "preview" : p))} />
                </Show>
                <Show when={props.loader} keyed fallback={
                  <img src={src} alt={props.alt} loading="lazy" decoding="async" draggable={false}
                    onLoad={() => src === props.src && setPic("ready")} onError={() => src === props.src && broken()} />
                }>
                  {(loader) => <WorkerPicture src={src} alt={props.alt} loader={loader}
                    onReady={() => src === props.src && setPic("ready")} onBroken={() => src === props.src && broken()} />}
                </Show>
              </>
            )}
          </Show>
        </Show>
        <Show when={props.sheen}><span class="q-tile-sheen" aria-hidden="true" /></Show>
        <Show when={count() > 0}>
          <span class="q-tile-count" aria-label={special() > 0 ? `${count()}, ${special()} ${SPECIAL_MARK}` : `${count()}`}>
            {capped(count())}
            <Show when={special() > 0}><span class="q-tile-special"> · {capped(special())}{SPECIAL_MARK}</span></Show>
          </span>
        </Show>
        <Show when={(props.onMore || props.onLess) && !props.disabled}>
          {/* Its own clicks stay its own: they don't select or open the tile. */}
          <div class="q-tile-step" onClick={(e) => e.stopPropagation()} onDblClick={(e) => e.stopPropagation()}>
            <button type="button" class="q-tile-step-btn" disabled={!props.onLess} aria-label={`One ${props.stepLabel ?? "copy"} less: ${props.alt}`}
              onClick={() => props.onLess?.()}>−</button>
            <span class="q-tile-step-n">{props.stepCount ?? count()}</span>
            <button type="button" class="q-tile-step-btn" disabled={!props.onMore} aria-label={`One ${props.stepLabel ?? "copy"} more: ${props.alt}`}
              onClick={() => props.onMore?.()}>+</button>
          </div>
        </Show>
      </div>
      <Show when={props.caption}><div class="q-tile-caption" title={props.caption}>{props.caption}</div></Show>
      <Show when={props.sub}><div class="q-tile-sub">{props.sub}</div></Show>
    </div>
  );
}

/** The picture as a worker decoded it, drawn into a canvas at the tile's size; a plain <img> if the worker can't. */
function WorkerPicture(props: { src: string; alt: string; loader: ImageLoader; onReady: () => void; onBroken: () => void }) {
  const [plain, setPlain] = createSignal(false);
  let canvas: HTMLCanvasElement | undefined;
  onMount(() => {
    const zone = canvas?.parentElement;
    const width = Math.max(zone?.clientWidth || 0, TILE_MIN_PX) * (globalThis.devicePixelRatio || 1);
    const cancel = props.loader.request(props.src, width, (bitmap) => {
      const ctx = bitmap && canvas?.getContext("2d");
      if (!bitmap || !ctx || !canvas) { setPlain(true); return; }
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      ctx.drawImage(bitmap, 0, 0);
      props.onReady();
    });
    onCleanup(cancel);
  });
  return (
    <Show when={!plain()} fallback={<img src={props.src} alt={props.alt} decoding="async" draggable={false} onLoad={props.onReady} onError={props.onBroken} />}>
      <canvas ref={canvas} role="img" aria-label={props.alt} />
    </Show>
  );
}
