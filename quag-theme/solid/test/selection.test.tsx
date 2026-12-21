import { afterEach, expect, it } from "vitest";
import { createRoot, createSignal, Show } from "solid-js";
import { render } from "solid-js/web";
import { ConfirmDialog, ContextMenu, createLinePicks, createSelection, DiffLine, type MenuAt } from "../src";

afterEach(() => { document.body.innerHTML = ""; });

const ev = (o: Partial<{ ctrlKey: boolean; metaKey: boolean; shiftKey: boolean }> = {}) => ({ ctrlKey: false, metaKey: false, shiftKey: false, ...o });

it("a selection: click, Ctrl-click, Shift-click, Shift ↓, Ctrl A", () => {
  createRoot((dispose) => {
    const s = createSelection(5);
    s.click(1, ev());
    s.click(3, ev({ shiftKey: true }));
    expect(s.items()).toEqual([1, 2, 3]);
    s.click(2, ev({ ctrlKey: true }));
    expect(s.items()).toEqual([1, 3]);
    s.click(0, ev());
    s.key(new KeyboardEvent("keydown", { key: "ArrowDown", shiftKey: true }));
    expect(s.items()).toEqual([0, 1]);
    s.key(new KeyboardEvent("keydown", { key: "a", ctrlKey: true }));
    expect(s.items()).toEqual([0, 1, 2, 3, 4]);
    s.resize(2);
    expect(s.items()).toEqual([0, 1]);
    dispose();
  });
});

it("line picks: a click flips one, a drag takes the range, a hunk handle all or none", () => {
  createRoot((dispose) => {
    const [p, setP] = createSignal([true, true, true, true]);
    const picks = createLinePicks(p, setP, () => [false, true, true, true]);
    picks.down(1);
    expect(p()).toEqual([true, false, true, true]);
    picks.enter(3);
    expect(p()).toEqual([true, false, false, false]);
    document.dispatchEvent(new Event("pointerup"));
    picks.enter(1); // the drag ended
    expect(picks.state(0, 3)).toBe("none");
    picks.hunk(0, 3);
    expect(picks.state(0, 3)).toBe("all");
    dispose();
  });
});

it("a diff line's gutter starts a pick and dims a line left out", () => {
  let started = 0;
  const root = document.body.appendChild(document.createElement("div"));
  render(() => <><DiffLine kind="add" text="x" pick="none" onPickStart={() => started++} /><DiffLine kind="same" text="y" pick={null} /></>, root);
  const [a, b] = [...document.querySelectorAll(".q-diff-line")];
  expect(a.classList.contains("is-out")).toBe(true);
  a.querySelector(".q-diff-pick")!.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, button: 0 }));
  expect(started).toBe(1);
  expect(b.querySelector(".q-diff-pick")!.getAttribute("role")).toBeNull();
});

it("a context menu runs the item, skips disabled ones, and closes on Esc", () => {
  const ran: string[] = [];
  const [at, setAt] = createSignal<MenuAt | null>({ x: 5, y: 5 });
  const root = document.body.appendChild(document.createElement("div"));
  render(() => (
    <Show when={at()}>{(a) => (
      <ContextMenu at={a()} onClose={() => setAt(null)} items={[
        { label: "Undo", disabled: true }, { label: "Ignore", onSelect: () => ran.push("ignore") },
        { label: "Discard", danger: true, onSelect: () => ran.push("discard") }]} />
    )}</Show>
  ), root);
  const items = [...document.querySelectorAll<HTMLButtonElement>(".q-context-menu [role=menuitem]")];
  expect(document.activeElement).toBe(items[1]);
  items[1].click();
  expect(ran).toEqual(["ignore"]);
  expect(document.querySelector(".q-context-menu")).toBeNull();
  setAt({ x: 5, y: 5 });
  document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
  expect(document.querySelector(".q-context-menu")).toBeNull();
});

it("a dialog with choices: the picked one has focus, Enter confirms it", () => {
  const [choice, setChoice] = createSignal(1);
  let confirmed = -1;
  const root = document.body.appendChild(document.createElement("div"));
  render(() => <ConfirmDialog open title="Switch branch" message="You have changes." confirmLabel="Switch"
    choices={["Leave them", "Bring them"]} choice={choice()} onChoice={setChoice}
    onConfirm={() => (confirmed = choice())} onCancel={() => {}} />, root);
  const radios = [...document.querySelectorAll<HTMLInputElement>("input[type=radio]")];
  expect(document.activeElement).toBe(radios[1]);
  radios[0].click();
  expect(choice()).toBe(0);
  radios[0].dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  expect(confirmed).toBe(0);
});
