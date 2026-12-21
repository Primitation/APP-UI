import { onCleanup, onMount } from "solid-js";
import { Portal } from "solid-js/web";
import { menuPlace } from "../selection";
import { Menu, type MenuItem } from "./Menu";

/** Where an item's menu was asked for: the pointer (right-click), or under the focused row (the Menu key or
 *  Shift F10: `menuAt(row)`). */
export interface MenuAt { x: number; y: number }

/** The point under an element, for a menu opened from the keyboard. */
export const menuAt = (el: Element): MenuAt => { const r = el.getBoundingClientRect(); return { x: r.left + 12, y: r.bottom }; };

/** True for the keys that open an item's menu from the keyboard (the Menu key, Shift F10). */
export const isMenuKey = (e: KeyboardEvent) => e.key === "ContextMenu" || (e.shiftKey && e.key === "F10");

/** MOLECULE · an item's menu, opened at a point (right-click, the Menu key, Shift F10): the Menu, placed right of
 *  and below the point and flipped when it doesn't fit (`menuPlace`, as every Quag stack). Focus starts on the
 *  first item; ↑ ↓ move, Enter runs; Esc, a click outside or choosing an item closes it. Render it only while it
 *  is open (`<Show when={at()}>`). */
export function ContextMenu(props: { items: MenuItem[]; at: MenuAt; label?: string; onClose: () => void }) {
  let box!: HTMLDivElement;
  const back = document.activeElement as HTMLElement | null;
  const close = () => { props.onClose(); back?.focus?.(); };
  const onKey = (e: KeyboardEvent) => { if (e.key === "Escape" || e.key === "Tab") { e.preventDefault(); e.stopPropagation(); close(); } };
  const onDown = (e: PointerEvent) => { if (!box.contains(e.target as Node)) close(); };
  onMount(() => {
    const [x, y] = menuPlace(props.at.x, props.at.y, box.offsetWidth, box.offsetHeight, window.innerWidth, window.innerHeight);
    box.style.left = `${x}px`;
    box.style.top = `${y}px`;
    box.style.visibility = "visible";
    box.querySelector<HTMLElement>("[role=menuitem]:not(:disabled)")?.focus();
    document.addEventListener("keydown", onKey, true);
    document.addEventListener("pointerdown", onDown, true);
  });
  onCleanup(() => { document.removeEventListener("keydown", onKey, true); document.removeEventListener("pointerdown", onDown, true); });
  return (
    <Portal>
      <div class="q-context-menu" ref={box} onContextMenu={(e) => e.preventDefault()}>
        <Menu items={props.items} label={props.label} onDone={close} />
      </div>
    </Portal>
  );
}
