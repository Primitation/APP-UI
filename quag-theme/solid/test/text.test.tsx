import { afterEach, expect, it } from "vitest";
import { render } from "solid-js/web";
import { ConfirmDialog, QUAG_TEXT_FR, qt, setQuagText } from "../src";

const EN_CANCEL = qt.cancel;
afterEach(() => { setQuagText({ cancel: EN_CANCEL }); document.body.innerHTML = ""; });

it("the library's own words follow the language set", () => {
  setQuagText(QUAG_TEXT_FR);
  const root = document.createElement("div");
  document.body.append(root);
  render(() => <ConfirmDialog open title="Supprimer ?" confirmLabel="Supprimer" message="" onConfirm={() => {}} onCancel={() => {}} />, root);
  expect([...document.querySelectorAll("button")].map((b) => b.textContent)).toContain("Annuler");
});
