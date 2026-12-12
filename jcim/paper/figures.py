#!/usr/bin/env python3
"""Draw the figures of the manuscript from the campaign rows.

    figures.py --eval ROWS.csv [ROWS.csv ...] --out DIR

Writes success_atomic.pdf (fraction of runs that have reached the global
minimum against evaluations spent, one panel per atomic cluster),
success_water.pdf (successful runs of twelve against the number of molecules)
and toc.pdf (the table of contents graphic, 3.25 in by 1.75 in).
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ATOMIC = [
    ("lj38", r"LJ$_{38}$"), ("lj75", r"LJ$_{75}$"), ("lj98", r"LJ$_{98}$"), ("lj104", r"LJ$_{104}$"),
    ("m80r6", r"M$_{80}$, $\rho=6$"), ("m80r14", r"M$_{80}$, $\rho=14$"), ("au38", r"Au$_{38}$"),
]
COLOR = {"anneal": "#1f5fa8", "gmin": "#c4561e", "gmin_default": "#7a7a7a"}
LABEL = {"anneal": "anneal", "gmin": "GMIN, tuned", "gmin_default": "GMIN, default"}
STYLE = {"anneal": "-", "gmin": "--", "gmin_default": ":"}
CODES = ("anneal", "gmin", "gmin_default")


def read(paths: list[Path]) -> dict:
    cells: dict = defaultdict(lambda: defaultdict(list))
    for p in paths:
        with open(p, newline="") as fh:
            for r in csv.DictReader(fh):
                cells[r["system"]][r["code"]].append(r)
    return cells


def ecdf(rows: list[dict]) -> tuple[list[float], list[float], float]:
    budget = float(rows[0]["budget"])
    hits = sorted(float(r.get("calls_to_hit") or r["calls"]) for r in rows if int(r["hit"]))
    xs, ys = [1.0], [0.0]
    for i, h in enumerate(hits, 1):
        xs += [h, h]
        ys += [(i - 1) / len(rows), i / len(rows)]
    xs.append(budget)
    ys.append(len(hits) / len(rows))
    return xs, ys, budget


def success_atomic(cells: dict, out: Path) -> None:
    present = [(s, lab) for s, lab in ATOMIC if s in cells]
    ncol = 4
    nrow = -(-len(present) // ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(7.0, 1.9 * nrow), sharey=True, squeeze=False)
    flat = axes.ravel()
    for ax, (s, lab) in zip(flat, present):
        for code in CODES:
            rows = cells[s].get(code)
            if not rows:
                continue
            xs, ys, budget = ecdf(rows)
            ax.plot(xs, ys, STYLE[code], color=COLOR[code], lw=1.5, label=LABEL[code])
            ax.set_xlim(1e2, budget)
        ax.set_xscale("log")
        ax.set_ylim(-0.03, 1.03)
        ax.set_title(lab, fontsize=9)
        ax.tick_params(labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
    for ax in flat[len(present):]:
        ax.axis("off")
    handles, labels = flat[0].get_legend_handles_labels()
    flat[len(present)].legend(handles, labels, loc="center", frameon=False, fontsize=9) if len(present) < len(flat) \
        else flat[0].legend(frameon=False, fontsize=7)
    for row in axes:
        row[0].set_ylabel("Fraction of runs at the\nglobal minimum", fontsize=8)
    fig.supxlabel("Evaluations of the energy and forces", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "success_atomic.pdf")
    plt.close(fig)


def water_cells(cells: dict) -> list[tuple[int, str]]:
    return sorted((int("".join(c for c in s if c.isdigit())[1:] or 0), s) for s in cells if s.startswith("tip4p"))


def success_water(cells: dict, out: Path, toc: bool = False) -> None:
    ws = water_cells(cells)
    if not ws:
        return
    fig, ax = plt.subplots(figsize=(3.25, 1.75) if toc else (3.4, 2.4))
    width = 0.27
    for k, code in enumerate(CODES):
        xs = [n + (k - 1) * width for n, s in ws if cells[s].get(code)]
        hs = [sum(int(r["hit"]) for r in cells[s][code]) for n, s in ws if cells[s].get(code)]
        ax.bar(xs, hs, width, color=COLOR[code], label=LABEL[code])
    ax.set_xticks([n for n, _ in ws])
    ax.set_yticks([0, 4, 8, 12])
    ax.set_ylim(0, 12.6)
    ax.tick_params(labelsize=6 if toc else 7)
    ax.set_xlabel(r"Molecules in (H$_2$O)$_n$", fontsize=7 if toc else 8)
    ax.set_ylabel("Runs of 12 at the\nglobal minimum", fontsize=7 if toc else 8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=6 if toc else 7, loc="upper right")
    fig.tight_layout()
    fig.savefig(out / ("toc.pdf" if toc else "success_water.pdf"))
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval", nargs="+", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cells = read(args.eval)
    success_atomic(cells, args.out)
    success_water(cells, args.out)
    success_water(cells, args.out, toc=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
