/** What kind of screen the app runs on (phones and tablets: touch, narrow). Read live, so a resize is seen. */
import { createSignal, onCleanup } from "solid-js";

const query = (q: string) => (typeof matchMedia === "function" ? matchMedia(q) : undefined);

/** A finger, not a mouse: no hover, no double-click. */
export const isTouch = () => !!query("(hover: none) and (pointer: coarse)")?.matches;

/** A signal that follows a media query (`"(max-width: 599px)"`). Call inside a component. */
export function createMedia(q: string) {
  const m = query(q);
  const [on, setOn] = createSignal(!!m?.matches);
  if (m) {
    const f = (e: MediaQueryListEvent) => setOn(e.matches);
    m.addEventListener("change", f);
    onCleanup(() => m.removeEventListener("change", f));
  }
  return on;
}

/** Phone width (STRUCTURE.md §7.5: below 600px one column, the panels become full-screen sheets). */
export const PHONE = "(max-width: 599px)";
