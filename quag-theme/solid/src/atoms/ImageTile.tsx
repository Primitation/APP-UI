import { createEffect, createSignal, on, Show } from "solid-js";
import { BADGE_MAX, TILE_RATIO } from "../constants";

export interface ImageTileProps {
  /** The picture. Missing or broken → the `alt` text in the picture zone (or the preview, if it loaded). */
  src?: string;
  /**
   * A small, low-quality copy of `src` (a mipmap level, e.g. 40 px wide): shown as soon as it arrives, under `src`,
   * which fades in over it once loaded. Big pictures and long grids feel instant.
   */
  preview?: string;
  alt: string;
  caption?: string;
  /** Second line, muted: number, rarity, date… */
  sub?: string;
  /** Badge in the corner (0 hides it, over BADGE_MAX shows `99+`). */
  count?: number;
  /** CSS aspect-ratio of the picture, e.g. "63 / 88" for a playing card. */
  ratio?: string;
  selected?: boolean;
  /** Faded picture and text: e.g. a card you don't own. */
  muted?: boolean;
  disabled?: boolean;
  onClick?: () => void;
  onDblClick?: () => void;
}

/**
 * ATOM · one picture with its caption: a playing card, a cover, a thumbnail.
 * States: loading (shimmer until the picture arrives), preview (the low-quality copy while the picture loads),
 * missing (alt text), normal, hover, selected (Quag border),
 * keyboard focus (outline, from its grid), muted, disabled.
 */
export function ImageTile(props: ImageTileProps) {
  const [pic, setPic] = createSignal<"loading" | "preview" | "ready" | "missing">(props.src ? "loading" : "missing");
  createEffect(on(() => props.src, (s) => setPic(s ? "loading" : "missing"), { defer: true }));
  // A broken picture over a good preview: keep the preview.
  const broken = () => setPic((p) => (p === "preview" ? "preview" : "missing"));
  const cls = () =>
    `q-tile${props.selected ? " is-selected" : ""}${props.muted ? " is-muted" : ""}${props.disabled ? " is-disabled" : ""}`;
  const count = () => props.count ?? 0;
  return (
    <div class={cls()} aria-disabled={props.disabled || undefined} onClick={() => !props.disabled && props.onClick?.()}
      onDblClick={() => !props.disabled && props.onDblClick?.()}>
      <div class="q-tile-pic" data-state={pic()} style={{ "aspect-ratio": props.ratio ?? TILE_RATIO }}>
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
                <img src={src} alt={props.alt} loading="lazy" decoding="async" draggable={false}
                  onLoad={() => src === props.src && setPic("ready")} onError={() => src === props.src && broken()} />
              </>
            )}
          </Show>
        </Show>
        <Show when={count() > 0}>
          <span class="q-tile-count" aria-label={`${count()}`}>{count() > BADGE_MAX ? `${BADGE_MAX}+` : count()}</span>
        </Show>
      </div>
      <Show when={props.caption}><div class="q-tile-caption" title={props.caption}>{props.caption}</div></Show>
      <Show when={props.sub}><div class="q-tile-sub">{props.sub}</div></Show>
    </div>
  );
}
