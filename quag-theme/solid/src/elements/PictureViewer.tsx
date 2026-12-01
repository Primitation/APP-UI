import { onCleanup, onMount, Show } from "solid-js";
import { Portal } from "solid-js/web";
import { qt } from "../text";

/**
 * ELEMENT (shared) · one picture as big as the window allows, centred, to look at or read (a card, a cover). A click
 * anywhere, its ✕ or Esc closes it. It's modal: the page's keys wait until it's closed.
 * No terminal form: a terminal can't draw the picture (its tile shows the alt text).
 */
export interface PictureViewerProps {
  open: boolean; src?: string; alt: string;
  /** CSS aspect-ratio of the picture ("63 / 88"): with it the picture grows to fill the window, even past its own size. */
  ratio?: string;
  sheen?: boolean; onClose: () => void;
}
export function PictureViewer(props: PictureViewerProps) {
  return (
    <Show when={props.open && props.src}>
      <Portal><ViewerBody {...props} /></Portal>
    </Show>
  );
}

function ViewerBody(props: PictureViewerProps) {
  // Esc is the viewer's while it's open: captured first, so the page doesn't also close or go back.
  const onKey = (e: KeyboardEvent) => {
    if (e.key !== "Escape") return;
    e.preventDefault(); e.stopImmediatePropagation(); props.onClose();
  };
  onMount(() => document.addEventListener("keydown", onKey, true));
  onCleanup(() => document.removeEventListener("keydown", onKey, true));
  return (
    <div class="q-backdrop q-viewer" role="dialog" aria-modal="true" aria-label={props.alt} onClick={() => props.onClose()}>
      <div class="q-viewer-pic" classList={{ "is-fit": !!props.ratio }} style={props.ratio ? { "--q-ratio": props.ratio } : undefined}>
        <img src={props.src} alt={props.alt} draggable={false} />
        <Show when={props.sheen}><span class="q-tile-sheen" aria-hidden="true" /></Show>
      </div>
      <button type="button" class="q-viewer-close" aria-label={qt.close} onClick={(e) => { e.stopPropagation(); props.onClose(); }}>✕</button>
    </div>
  );
}
