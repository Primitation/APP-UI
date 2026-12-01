import { createSignal, type JSX, onCleanup, onMount, Show } from "solid-js";
import { qt } from "../text";

export interface AppShellProps {
  header: JSX.Element;
  nav?: JSX.Element;
  inspector?: JSX.Element;
  status?: JSX.Element;
  /** Below 1280px the inspector becomes a drawer (below 600px a full-screen sheet): set this to show it. */
  inspectorOpen?: boolean;
  /** Closes the inspector drawer (its ✕ and the backdrop). Without it the drawer has no close button. */
  onInspectorClose?: () => void;
  /** Below 960px the nav hides behind a ☰ button; set this to control it yourself. */
  navOpen?: boolean;
  children: JSX.Element;
}

/** UI · the page skeleton (STRUCTURE.md §7). Pages fill the zones with ELEMENTS only.
 *  Narrow screens: the nav opens from a ☰ button and closes once something in it is picked; drawers get a backdrop. */
export function AppShell(props: AppShellProps) {
  const [menu, setMenu] = createSignal(false);
  const navOpen = () => props.navOpen ?? menu();
  const cls = () =>
    ["q-app", props.inspector && "has-inspector", !props.nav && "no-nav", props.inspectorOpen && "is-inspector-open", navOpen() && "is-nav-open"]
      .filter(Boolean)
      .join(" ");
  // A pick in the drawer (a page, a set) closes it; typing in a field doesn't.
  const picked = (e: MouseEvent) => { if ((e.target as HTMLElement).closest("button, a")) setMenu(false); };
  // Esc closes the open menu before the page's own Esc (captured, so the page doesn't also go back).
  const esc = (e: KeyboardEvent) => { if (e.key === "Escape" && menu()) { setMenu(false); e.stopImmediatePropagation(); } };
  onMount(() => document.addEventListener("keydown", esc, true));
  onCleanup(() => document.removeEventListener("keydown", esc, true));
  return (
    <div class={cls()}>
      <Show when={props.nav}>
        <button type="button" class="q-nav-toggle" aria-label={qt.menu} aria-expanded={navOpen()} onClick={() => setMenu(!menu())}>☰</button>
        <aside class="q-sidebar" onClick={picked}>{props.nav}</aside>
        <div class="q-scrim q-scrim-nav" onClick={() => setMenu(false)} />
      </Show>
      {props.header}
      <main class="q-main">{props.children}</main>
      <Show when={props.inspector}>
        <aside class="q-inspector">
          <Show when={props.onInspectorClose}>
            <button type="button" class="q-inspector-close" aria-label={qt.close} onClick={() => props.onInspectorClose?.()}>✕</button>
          </Show>
          {props.inspector}
        </aside>
        <Show when={props.onInspectorClose}><div class="q-scrim q-scrim-insp" onClick={() => props.onInspectorClose?.()} /></Show>
      </Show>
      {props.status}
    </div>
  );
}

/** UI · page title row: h1 left, page-level actions right. */
export function PageHead(props: { title: string; children?: JSX.Element }) {
  return (
    <div class="q-page-head">
      <h1>{props.title}</h1>
      {props.children}
    </div>
  );
}

/** UI · page layouts (STRUCTURE.md §7.3). */
export function Layout(props: { kind: "form" | "focus" | "dashboard" | "stream" | "workspace"; children: JSX.Element }) {
  return <div class={`q-layout-${props.kind}`}>{props.children}</div>;
}
