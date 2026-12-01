import { afterEach, expect, it } from "vitest";
import { render } from "solid-js/web";
import { AppShell } from "../src";

afterEach(() => { document.body.innerHTML = ""; });

it("the ☰ opens the nav and a pick in it closes it; the inspector's ✕ calls onInspectorClose", () => {
  const root = document.createElement("div");
  document.body.append(root);
  let closed = 0;
  render(() => (
    <AppShell header={<header />} nav={<button class="pick">Decks</button>} inspector={<p>card</p>} inspectorOpen
      onInspectorClose={() => closed++}>
      <p>content</p>
    </AppShell>
  ), root);
  const app = document.querySelector(".q-app")!;
  (document.querySelector(".q-nav-toggle") as HTMLElement).click();
  expect(app.classList.contains("is-nav-open")).toBe(true);
  (document.querySelector(".pick") as HTMLElement).click();
  expect(app.classList.contains("is-nav-open")).toBe(false);
  (document.querySelector(".q-inspector-close") as HTMLElement).click();
  expect(closed).toBe(1);
});
