import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

/** quag.css as written: the rules that style buttons, in order. */
const css = readFileSync(join(__dirname, "../web/quag.css"), "utf8");
const rules = css.split("\n").filter((l) => l.startsWith(".q-btn"));
const at = (selector: string) => rules.findIndex((r) => r.split("{")[0].split(",").map((s) => s.trim()).includes(selector));

describe("a disabled button never looks pressable (every kind)", () => {
  it("the disabled rule comes after every kind's own rule, so it wins", () => {
    for (const kind of ["primary", "danger", "ghost"]) {
      const own = at(`.q-btn.q-${kind}`);
      const disabled = at(`.q-btn.q-${kind}:disabled`);
      expect(own, kind).toBeGreaterThanOrEqual(0);
      expect(disabled, `${kind}: no disabled rule`).toBeGreaterThan(own);
    }
    expect(at(".q-btn:disabled")).toBeGreaterThan(at(".q-btn"));
  });
  it("no hover or press on a disabled button", () => {
    for (const r of rules.filter((r) => /:(hover|active)/.test(r.split("{")[0]))) expect(r).toContain(":not(:disabled)");
  });
});
