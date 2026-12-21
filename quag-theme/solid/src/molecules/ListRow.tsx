import { For, type JSX, Show } from "solid-js";
import { Status, type StatusKind, Tag } from "../atoms";

export interface ListRowProps {
  title: JSX.Element;
  /** undefined = no checkbox column; true/false = done/open circle */
  check?: boolean;
  tags?: string[];
  status?: StatusKind;
  meta?: string;
  metaAccent?: boolean;
  selected?: boolean;
  /** the click (Ctrl / Shift with it: give it to a `createSelection`) */
  onClick?: (e: MouseEvent) => void;
  /** right-click: open the row's ContextMenu at the pointer */
  onContextMenu?: (e: MouseEvent) => void;
}

/** MOLECULE · one list row: check + title on the left; tags, status, meta right-aligned. */
export function ListRow(props: ListRowProps) {
  const cls = () => `q-row${props.selected ? " is-selected" : ""}${props.check ? " is-done" : ""}`;
  return (
    <li class={cls()} onClick={(e) => props.onClick?.(e)} aria-selected={props.selected}
      onContextMenu={props.onContextMenu && ((e) => { e.preventDefault(); props.onContextMenu!(e); })}>
      <Show when={props.check !== undefined}>
        <span class={`q-row-check${props.check ? " on" : ""}`} aria-hidden="true" />
      </Show>
      <span class="q-row-title">{props.title}</span>
      <For each={props.tags ?? []}>{(t) => <Tag>{t}</Tag>}</For>
      <span class="q-row-status"><Show when={props.status}>{(s) => <Status kind={s()} />}</Show></span>
      <Show when={props.meta}>
        <span class={`q-row-meta${props.metaAccent ? " accent" : ""}`}>{props.meta}</span>
      </Show>
    </li>
  );
}

/** MOLECULE container for ListRows. */
export function List(props: { children: JSX.Element; label?: string; multi?: boolean; onKeyDown?: (e: KeyboardEvent) => void }) {
  return (
    <ul class="q-list" role="listbox" aria-label={props.label} aria-multiselectable={props.multi || undefined}
      tabIndex={props.onKeyDown ? 0 : undefined} onKeyDown={(e) => props.onKeyDown?.(e)}>
      {props.children}
    </ul>
  );
}
