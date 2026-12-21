"""The shared cases (core/cases.tsv) through the Python API: what Python apps get is what every stack gets."""
from __future__ import annotations

import math
from pathlib import Path

import pytest

from quag import core

CASES = Path(__file__).resolve().parents[2] / "core" / "cases.tsv"


def arg(s: str) -> str:
    return "" if s == '""' else s


def f(s: str) -> float:
    return float("nan") if s.lower() == "nan" else float(s)


def status(s) -> str:
    return "none" if s is None else s.name.lower()


def points(s: str) -> list[tuple[float, float]]:
    return [tuple(map(float, p.split(":"))) for p in s.split("|")]


def rng(s: str) -> tuple[float, float]:
    a, b = s.split(":")
    return float(a), float(b)


def close(a, b) -> bool:
    return len(a) == len(b) and all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(a, b, strict=True))


def lines():
    out = []
    for no, line in enumerate(CASES.read_text(encoding="utf-8").splitlines(), 1):
        if line and not line.startswith("#"):
            out.append((no, line.split("\t")))
    return out


def mask(s: str) -> list[bool]:
    return [ch == "1" for ch in arg(s)]


def unmask(m) -> str:
    return "".join("1" if b else "0" for b in m)


def test_shared_cases():
    km: list[core.Binding] = []
    failures, checks = [], 0
    for no, c in lines():
        fn = c[0]
        keymap = core.Keymap(km)
        if fn == "binding":
            km.append(core.Binding(arg(c[1]), arg(c[2]), arg(c[3]), arg(c[4]), arg(c[5]), arg(c[6]), c[7] == "true"))
            continue
        if fn == "width": want, got = c[2], str(core.width(arg(c[1])))
        elif fn == "truncate": want, got = arg(c[3]), core.truncate(arg(c[1]), int(c[2]))
        elif fn == "wrap": want, got = arg(c[3]), "|".join(core.wrap(arg(c[1]), int(c[2])))
        elif fn == "contains_fold": want, got = c[3], str(core.contains_fold(arg(c[1]), arg(c[2]))).lower()
        elif fn == "fmt_bytes": want, got = c[2], core.fmt_bytes(int(c[1]))
        elif fn == "fmt_bytes_of": want, got = c[3], core.fmt_bytes_of(int(c[1]), int(c[2]))
        elif fn == "fmt_age": want, got = c[2], core.fmt_age(int(c[1]))
        elif fn == "fmt_uptime": want, got = c[2], core.fmt_uptime(int(c[1]))
        elif fn == "fmt_num": want, got = c[3], core.fmt_num(f(c[1]), arg(c[2]))
        elif fn == "fmt_delta": want, got = c[2], core.fmt_delta(f(c[1]))[0]
        elif fn == "delta_status": want, got = c[3], status(core.fmt_delta(f(c[1]), c[2] == "true")[1])
        elif fn == "freshness":
            t, s = core.fmt_freshness(int(c[1]), int(c[2]))
            want, got = f"{c[3]}|{c[4]}", f"{t}|{status(s)}"
        elif fn == "short_id": want, got = c[2], core.short_id(arg(c[1]))
        elif fn == "secret": want, got = c[2], core.fmt_secret(arg(c[1]))
        elif fn == "run":
            r = core.RunState(core.RunKind[c[1].upper()], int(c[2]))
            want, got = "|".join(c[3:7]), f"{r.label}|{status(r.status)}|{str(r.busy).lower()}|{str(r.up).lower()}"
        elif fn == "km_find":
            b = keymap.find(arg(c[1]))
            want, got = c[2], str(km.index(b) if b else -1)
        elif fn == "km_hints": want, got = c[1], "|".join(str(next(i for i, b in enumerate(km) if b.key == k)) for k, _ in keymap.hints())
        elif fn == "km_groups": want, got = c[1], "|".join(str(km.index(bs[0])) for _, bs in keymap.groups())
        elif fn == "km_commands": want, got = c[2], "|".join(str(km.index(b)) for b in keymap.commands(arg(c[1])))
        elif fn == "key_matches": want, got = c[3], str(core.key_matches(arg(c[1]), arg(c[2]))).lower()
        elif fn == "grid_move": want, got = c[5], str(core.grid_move(int(c[1]), c[2], int(c[3]), int(c[4])))
        elif fn == "select_click":
            sel, anchor = core.select_click(mask(c[1]), int(c[2]), int(c[3]), "toggle" in c[4], "range" in c[4])
            want, got = f"{arg(c[5])}|{c[6]}", f"{unmask(sel)}|{anchor}"
        elif fn == "select_move":
            sel, cur = core.select_move(mask(c[1]), int(c[2]), int(c[3]), int(c[4]), c[5] == "true")
            want, got = f"{arg(c[6])}|{c[7]}", f"{unmask(sel)}|{cur}"
        elif fn == "select_all": want, got = arg(c[2]), unmask(core.select_all(mask(c[1])))
        elif fn == "pick_range": want, got = c[5], unmask(core.pick_range(mask(c[1]), mask(c[2]), int(c[3]), int(c[4])))
        elif fn == "pick_block": want, got = c[5], unmask(core.pick_block(mask(c[1]), mask(c[2]), int(c[3]), int(c[4])))
        elif fn == "pick_state": want, got = c[5], core.pick_state(mask(c[1]), mask(c[2]), int(c[3]), int(c[4]))
        elif fn == "menu_place":
            x, y = core.menu_place((f(c[1]), f(c[2])), (f(c[3]), f(c[4])), (f(c[5]), f(c[6])))
            want, got = c[7], f"{x:g}:{y:g}"
        elif fn == "grid_cols": want, got = c[4], str(core.grid_cols(int(c[1]), int(c[2]), int(c[3])))
        elif fn == "button_step": want, got = c[4], str(core.button_step(int(c[1]), int(c[2]), c[3]))
        elif fn == "button_press":
            k = core.button_press(int(c[1]), int(c[2]))
            want, got = c[3], str(-1 if k is None else k)
        elif fn == "progress_cells": want, got = c[3], str(core.progress_cells(f(c[1]), int(c[2])))
        elif fn == "progress_halves": want, got = c[3], str(core.progress_halves(f(c[1]), int(c[2])))
        elif fn == "progress_eighths": want, got = c[3], str(core.progress_eighths(f(c[1]), int(c[2])))
        elif fn == "step_segments": want, got = c[3], "|".join(f"{x}:{w}" for x, w in core.step_segments(int(c[1]), int(c[2])))
        elif fn == "step_halves": want, got = c[5], str(core.step_halves(int(c[1]), int(c[2]), f(c[3]), int(c[4])))
        elif fn == "usage_status": want, got = c[2], status(core.usage_status(f(c[1])))
        elif fn == "ticks": want, got = c[2], str(core.ticks(int(c[1])))
        elif fn == "ticks_in": want, got = c[2], str(core.ticks_in(int(c[1])))
        elif fn == "spinner": want, got = c[2], core.spinner(int(c[1]))
        elif fn == "size_class": want, got = c[2], core.size_class(int(c[1])).name.lower()
        elif fn == "label_hex": want, got = arg(c[2]), core.label_hex(int(c[1]))
        elif fn == "label_name": want, got = arg(c[2]), core.label_name(int(c[1]))
        elif fn == "label_of":
            i = core.label_of(arg(c[1]))
            want, got = c[2], str(-1 if i is None else i)
        elif fn == "nearest_256": want, got = c[2], str(core.nearest_256(int(c[1][1:], 16)))
        elif fn == "shares":
            want, got = "=", "=" if close(core.shares([float(x) for x in c[1].split("|")]), [float(x) for x in c[2].split("|")]) else c[1]
        elif fn == "ruler_step": want, got = "=", "=" if math.isclose(core.ruler_step(f(c[1]), f(c[2])), f(c[3]), abs_tol=1e-9) else c[3]
        elif fn == "nudge_point":
            p = core.nudge_point(points(c[1]), int(c[2]), f(c[3]), f(c[4]), rng(c[5]), rng(c[6]))
            flat = lambda v: [x for q in v for x in q]  # noqa: E731
            want, got = "=", "=" if close(flat(p), flat(points(c[7]))) else str(p)
        else:
            pytest.fail(f"cases.tsv:{no}: unknown function {fn}")
        checks += 1
        if want != got:
            failures.append(f"cases.tsv:{no} {fn}: want [{want}] got [{got}]")
    assert not failures, "\n".join(failures)
    assert checks == sum(1 for _, c in lines() if c[0] != "binding"), "every case line runs"
