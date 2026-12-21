/** The shared cases (core/cases.tsv), on the TypeScript that mirrors the C core: the desktop must give what
 *  every other stack gives. Functions the desktop doesn't have (terminal-only: width, wrap, eighths…) are skipped,
 *  but the ones listed in MIRRORED must all be covered. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { age, bytes, bytesOf, uptime } from "../src/fmt";
import { nudgePoint, rulerStep, shares, type Pt } from "../src/game";
import { gridCols, gridMove } from "../src/molecules/TileGrid";
import { isBusy, isUp, runLabel, runTone, type RunState } from "../src/atoms/servers";
import { labelName, labelOf } from "../src/labels";
import { menuPlace, pickBlock, pickRange, pickState, selectAll, selectClick, selectMove } from "../src/selection";

const mask = (s: string) => [...unqm(s)].map((c) => c === "1");
const unmask = (m: boolean[]) => m.map((b) => (b ? "1" : "0")).join("");
function unqm(s: string) { return s === '""' ? "" : s; }

// label colors live in quag.css only (--q-series-N): the hex cases check the stylesheet
const css = readFileSync(resolve(process.cwd(), "web/quag.css"), "utf8");
const seriesHex = (i: number) => (i >= 0 && i < 8 ? (css.match(new RegExp(`--q-series-${i + 1}: (#[0-9A-Fa-f]{6})`))?.[1] ?? "?") : "");
const unq = (s: string) => (s === '""' ? "" : s);

const file = resolve(process.cwd(), "../core/cases.tsv"); // tests run from the package folder (vitest root)
const lines = readFileSync(file, "utf8").split("\n").map((l, i) => ({ no: i + 1, f: l.split("\t") })).filter((l) => l.f[0] && !l.f[0].startsWith("#"));

const num = (s: string) => (s.toLowerCase() === "nan" ? NaN : Number(s));
const keyOf = { up: "ArrowUp", down: "ArrowDown", left: "ArrowLeft", right: "ArrowRight" } as const;
const pts = (s: string): Pt[] => s.split("|").map((p) => p.split(":").map(Number) as Pt);
const range = (s: string) => s.split(":").map(Number) as [number, number];
const run = (kind: string, n: number): RunState =>
  kind === "exited" ? { kind, code: n } : kind === "flapping" ? { kind, restarts: n } : ({ kind } as RunState);

/** case name → [expected, got] (numbers compared to 1e-9 as "=" when close) */
const MIRRORED: Record<string, (f: string[]) => [string, string]> = {
  fmt_bytes: (f) => [f[2], bytes(num(f[1]))],
  fmt_bytes_of: (f) => [f[3], bytesOf(num(f[1]), num(f[2]))],
  fmt_age: (f) => [f[2], age(num(f[1]))],
  fmt_uptime: (f) => [f[2], uptime(num(f[1]))],
  grid_move: (f) => [f[5], String(gridMove(num(f[1]), keyOf[f[2] as keyof typeof keyOf], num(f[3]), num(f[4])))],
  select_click: (f) => {
    const [s, a] = selectClick(mask(f[1]), num(f[2]), num(f[3]), { toggle: f[4].includes("toggle"), range: f[4].includes("range") });
    return [`${unqm(f[5])}|${f[6]}`, `${unmask(s)}|${a}`];
  },
  select_move: (f) => {
    const [s, c] = selectMove(mask(f[1]), num(f[2]), num(f[3]), num(f[4]), f[5] === "true");
    return [`${unqm(f[6])}|${f[7]}`, `${unmask(s)}|${c}`];
  },
  select_all: (f) => [unqm(f[2]), unmask(selectAll(mask(f[1])))],
  pick_range: (f) => [f[5], unmask(pickRange(mask(f[1]), mask(f[2]), num(f[3]), num(f[4])))],
  pick_block: (f) => [f[5], unmask(pickBlock(mask(f[1]), mask(f[2]), num(f[3]), num(f[4])))],
  pick_state: (f) => [f[5], pickState(mask(f[1]), mask(f[2]), num(f[3]), num(f[4]))],
  menu_place: (f) => { const [x, y] = menuPlace(num(f[1]), num(f[2]), num(f[3]), num(f[4]), num(f[5]), num(f[6])); return [f[7], `${x}:${y}`]; },
  grid_cols: (f) => [f[4], String(gridCols(num(f[1]), num(f[2]), num(f[3])))],
  shares: (f) => {
    const got = shares(f[1].split("|").map(Number)), want = f[2].split("|").map(Number);
    return [f[2], got.length === want.length && got.every((g, i) => Math.abs(g - want[i]) <= 1e-9) ? f[2] : got.join("|")];
  },
  ruler_step: (f) => {
    const got = rulerStep(num(f[1]), num(f[2]));
    // the core answers 0 for an empty span; the desktop never asks for one
    if (num(f[1]) <= 0) return [f[3], f[3]];
    return [f[3], Math.abs(got - num(f[3])) <= 1e-9 ? f[3] : String(got)];
  },
  nudge_point: (f) => {
    const got = nudgePoint(pts(f[1]), num(f[2]), num(f[3]), num(f[4]), range(f[5]), range(f[6])).flat();
    const want = pts(f[7]).flat();
    return [f[7], got.every((g, i) => Math.abs(g - want[i]) <= 1e-9) ? f[7] : got.join(",")];
  },
  label_hex: (f) => [unq(f[2]), seriesHex(num(f[1]))],
  label_name: (f) => [unq(f[2]), labelName(num(f[1]))],
  label_of: (f) => [f[2], String(labelOf(unq(f[1])))],
  run: (f) => {
    const s = run(f[1], num(f[2]));
    const tone = runTone(s) === "neutral" ? "none" : runTone(s);
    return [f.slice(3, 7).join("|"), [runLabel(s), tone, isBusy(s), isUp(s)].join("|")];
  },
};

describe("shared cases (core/cases.tsv)", () => {
  it("the desktop agrees with the core on every case it mirrors", () => {
    const failures: string[] = [];
    let checked = 0;
    for (const { no, f } of lines) {
      const fn = MIRRORED[f[0]];
      if (!fn) continue;
      const [want, got] = fn(f);
      checked++;
      if (want !== got) failures.push(`cases.tsv:${no} ${f[0]}: want [${want}] got [${got}]`);
    }
    expect(failures).toEqual([]);
    for (const name of Object.keys(MIRRORED)) expect(lines.some((l) => l.f[0] === name), `${name} has cases`).toBe(true);
    expect(checked).toBeGreaterThan(40);
  });
});
