#!/usr/bin/env python3
"""Draw the structures found and the record of the minima visited.

    figures_structures.py --xyz DIR --cells cells.csv --minima DIR --out DIR

--xyz     directory with one <cell>.xyz per cluster, the lowest structure
          found by the recommended configuration over the twelve seeds
--cells   cells.csv with columns system, hits, lowest, reference and the
          point group at three tolerances
--minima  directory with <variant>/<cell>/s<seed>.min, one row per
          relaxation: charged step_cap evals energy gmax [coords]

Writes structures.pdf and minima_trace.pdf.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 7,
        "axes.linewidth": 0.5,
        "pdf.fonttype": 42,
    }
)

LABEL = {
    "lj38": r"LJ$_{38}$",
    "lj75": r"LJ$_{75}$",
    "lj98": r"LJ$_{98}$",
    "lj104": r"LJ$_{104}$",
    "m80r6": r"M$_{80}$, $\rho=6$",
    "m80r14": r"M$_{80}$, $\rho=14$",
    "au38": r"Au$_{38}$",
    "tip4p8": r"(H$_2$O)$_{8}$",
    "tip4p12": r"(H$_2$O)$_{12}$",
    "tip4p16": r"(H$_2$O)$_{16}$",
    "tip4p20": r"(H$_2$O)$_{20}$",
    "tip4p21": r"(H$_2$O)$_{21}$",
}
ORDER = list(LABEL)
BLUE = "#3b78b5"
GOLD = "#d9a441"
RED = "#c8443c"
REFERENCE = {"lj38": -173.928427, "lj75": -397.492331, "lj98": -543.665361}


def read_xyz(path: Path):
    lines = path.read_text().splitlines()
    n = int(lines[0])
    species, coords = [], []
    for line in lines[2 : 2 + n]:
        parts = line.split()
        species.append(parts[0])
        coords.append([float(v) for v in parts[1:4]])
    return species, np.array(coords)


def principal_view(coords: np.ndarray) -> np.ndarray:
    """Rotate so that the axis of largest spread is horizontal and the
    axis of smallest spread points at the viewer."""
    centred = coords - coords.mean(axis=0)
    _, _, vt = np.linalg.svd(centred, full_matrices=False)
    return centred @ vt.T


def draw_atoms(ax, species, coords, bond: float, colour: str) -> None:
    xyz = principal_view(coords)
    order = np.argsort(xyz[:, 2])
    span = np.ptp(xyz[:, 2]) or 1.0
    n = len(xyz)
    for i in range(n):
        for j in range(i + 1, n):
            if np.linalg.norm(xyz[i] - xyz[j]) < bond:
                ax.plot(
                    [xyz[i, 0], xyz[j, 0]],
                    [xyz[i, 1], xyz[j, 1]],
                    color="0.45",
                    lw=0.25,
                    zorder=float(min(xyz[i, 2], xyz[j, 2])),
                )
    for i in order:
        shade = 0.55 + 0.45 * (xyz[i, 2] - xyz[:, 2].min()) / span
        ax.scatter(
            xyz[i, 0],
            xyz[i, 1],
            s=34,
            color=colour,
            alpha=shade,
            edgecolors="k",
            linewidths=0.3,
            zorder=float(xyz[i, 2]) + 0.01,
        )


def draw_water(ax, species, coords) -> None:
    xyz = principal_view(coords)
    oxygen = [i for i, s in enumerate(species) if s == "O"]
    hydrogen = [i for i, s in enumerate(species) if s == "H"]
    for h in hydrogen:
        dist = sorted((np.linalg.norm(xyz[h] - xyz[o]), o) for o in oxygen)
        (d0, o0), (d1, o1) = dist[0], dist[1]
        ax.plot([xyz[h, 0], xyz[o0, 0]], [xyz[h, 1], xyz[o0, 1]], color="0.2", lw=0.6, zorder=1)
        if d1 < 2.5:
            ax.plot(
                [xyz[h, 0], xyz[o1, 0]],
                [xyz[h, 1], xyz[o1, 1]],
                color=BLUE,
                lw=0.4,
                ls=(0, (2, 1.5)),
                zorder=0,
            )
    ax.scatter(xyz[hydrogen, 0], xyz[hydrogen, 1], s=5, color="white", edgecolors="k", linewidths=0.3, zorder=2)
    ax.scatter(xyz[oxygen, 0], xyz[oxygen, 1], s=20, color=RED, edgecolors="k", linewidths=0.3, zorder=3)


def structures(xyz_dir: Path, cells_csv: Path, out: Path) -> None:
    cells = {row["system"]: row for row in csv.DictReader(cells_csv.open())}
    present = [c for c in ORDER if (xyz_dir / f"{c}.xyz").exists()]
    cols = 4
    rows = -(-len(present) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(7.0, 1.95 * rows))
    for ax in axes.ravel():
        ax.set_axis_off()
    for ax, cell in zip(axes.ravel(), present):
        species, coords = read_xyz(xyz_dir / f"{cell}.xyz")
        if cell.startswith("tip4p"):
            draw_water(ax, species, coords)
        else:
            nn = np.median(
                [np.sort(np.linalg.norm(coords - p, axis=1))[1] for p in coords]
            )
            draw_atoms(ax, species, coords, 1.2 * nn, GOLD if cell == "au38" else BLUE)
        ax.set_aspect("equal")
        ax.margins(0.08)
        row = cells[cell]
        groups = {row["pg_tol_0.01"], row["pg_tol_0.05"], row["pg_tol_0.10"]}
        group = row["pg_tol_0.01"] if len(groups) == 1 else "/".join(
            dict.fromkeys([row["pg_tol_0.01"], row["pg_tol_0.05"], row["pg_tol_0.10"]])
        )
        gap = float(row["lowest"]) - float(row["reference"])
        status = "global minimum" if gap < 1e-3 else f"{gap:.2f} above"
        ax.set_title(
            f"{LABEL[cell]}   {group}\n{float(row['lowest']):.4f}, {status}\n{row['hits']} of {row['runs']} runs",
            fontsize=6.5,
            pad=2,
        )
    fig.tight_layout(pad=0.4)
    fig.savefig(out / "structures.pdf")
    plt.close(fig)


def read_trace(path: Path):
    charged, energy = [], []
    with path.open() as handle:
        for line in handle:
            parts = line.split(None, 5)
            if len(parts) < 6:
                continue  # a relaxation that was not carried to convergence
            charged.append(int(parts[0]))
            energy.append(float(parts[3]))
    order = np.argsort(charged, kind="stable")
    return np.array(charged)[order], np.array(energy)[order]


def minima_trace(minima_dir: Path, out: Path) -> None:
    variants = (("minima-bh", "base", "0.35"), ("minima-rec", "recommended", RED))
    cells = ("lj38", "lj75", "lj98")
    fig, axes = plt.subplots(2, 3, figsize=(7.0, 3.6), sharey="row")
    for col, cell in enumerate(cells):
        for row, (variant, name, colour) in enumerate(variants):
            ax = axes[row, col]
            files = sorted((minima_dir / variant / cell).glob("s*.min"))
            for path in files[:3]:
                charged, energy = read_trace(path)
                if not len(charged):
                    continue
                gap = np.maximum(energy - REFERENCE[cell], 1e-4)
                ax.scatter(charged, gap, s=0.6, color=colour, alpha=0.25, linewidths=0, rasterized=True)
                ax.step(charged, np.minimum.accumulate(gap), where="post", color="k", lw=0.5)
            ax.set_yscale("log")
            ax.set_ylim(5e-5, 30)
            ax.ticklabel_format(axis="x", style="sci", scilimits=(0, 0))
            ax.xaxis.get_offset_text().set_fontsize(6)
            if row == 0:
                ax.set_title(LABEL[cell], fontsize=7.5)
            if row == 1:
                ax.set_xlabel("evaluations")
            if col == 0:
                ax.set_ylabel(f"{name}\nenergy above the\nglobal minimum")
    fig.tight_layout(pad=0.5)
    fig.savefig(out / "minima_trace.pdf", dpi=400)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--xyz", type=Path, required=True)
    parser.add_argument("--cells", type=Path, required=True)
    parser.add_argument("--minima", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    structures(args.xyz, args.cells, args.out)
    minima_trace(args.minima, args.out)


if __name__ == "__main__":
    main()
