"""Item 1: rows, lowest structures and point groups from results/runs/best.

Usage: collect_structures.py SCRATCH_ROOT

Writes results/item1/rows.csv (one row per run), results/item1/cells.csv
(per cell), results/item1/structures.csv (point group of every seed's final
structure) and results/item1/xyz/<cell>.xyz (lowest structure of the cell;
ties go to the lowest seed). Atomic clusters are written with the element
Ar (Lennard-Jones, Morse; reduced units) or Au (Gupta, angstrom); water as
O, H, H in angstrom with energies in kJ/mol.

Point groups are pymatgen PointGroupAnalyzer.sch_symbol at three distance
tolerances, each a fraction of the median nearest-neighbour distance of the
structure: 0.01, 0.05 and 0.10 (eigen_tolerance 0.01, matrix_tolerance 0.1).
"""

import csv
import statistics
import sys
from pathlib import Path

import numpy as np
from pymatgen.core import Molecule
from pymatgen.symmetry.analyzer import PointGroupAnalyzer

CELLS = [
    ("lj38", "Ar", -173.928427, 12, 41410),
    ("lj75", "Ar", -397.492331, 5, 4000000),
    ("lj98", "Ar", -543.665361, 7, 3170132),
    ("lj104", "Ar", -582.086642, 5, 4000000),
    ("m80r6", "Ar", -378.333471, 12, 62752),
    ("m80r14", "Ar", -340.811371, 6, 3923646),
    ("au38", "Au", -130.54001708, 10, 148420),
    ("tip4p8", None, None, 12, 6339),
    ("tip4p12", None, None, 12, 41418),
    ("tip4p16", None, None, 2, 2000000),
    ("tip4p20", None, None, 6, 1686250),
    ("tip4p21", None, None, 0, 2000000),
]
FRACTIONS = (0.01, 0.05, 0.10)
COLUMNS = ["system", "code", "seed", "budget", "hit", "evals_to_hit", "charged", "wall_s", "best"]


def parse_out(path: Path) -> dict:
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        if line.startswith("system,code,seed"):
            return dict(zip(line.split(","), lines[index + 1].split(",")))
    for line in lines:
        if line.startswith("h2h_row "):
            fields = dict(part.split("=", 1) for part in line.split()[1:])
            fields["hit"] = "true" if fields["hit"] == "1" else "false"
            return fields
    raise RuntimeError(f"{path}: no row")


def read_best(path: Path) -> np.ndarray:
    return np.loadtxt(path).reshape(-1, 3)


def read_xyz(path: Path):
    lines = path.read_text().splitlines()
    n = int(lines[0])
    symbols, coords = [], []
    for line in lines[2 : 2 + n]:
        parts = line.split()
        symbols.append(parts[0])
        coords.append([float(v) for v in parts[1:4]])
    return symbols, np.array(coords), lines[1]


def nearest_median(coords: np.ndarray) -> float:
    d = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2)
    np.fill_diagonal(d, np.inf)
    return float(np.median(d.min(axis=1)))


def point_groups(symbols, coords):
    scale = nearest_median(coords)
    mol = Molecule(symbols, coords)
    found = []
    for fraction in FRACTIONS:
        try:
            found.append(PointGroupAnalyzer(mol, tolerance=fraction * scale).sch_symbol)
        except Exception as err:  # noqa: BLE001
            found.append(f"error:{type(err).__name__}")
    return scale, found


def main() -> int:
    root = Path(sys.argv[1])
    runs = root / "results" / "runs" / "best"
    out = root / "results" / "item1"
    (out / "xyz").mkdir(parents=True, exist_ok=True)
    tip_refs = {}
    with (root / "src" / "data" / "tip4p_ccd.csv").open() as handle:
        for row in csv.DictReader(handle):
            tip_refs[int(row["n"])] = float(row["energy"])
    rows, cells, structures = [], [], []
    for cell, element, reference, stored_hits, stored_median in CELLS:
        water = cell.startswith("tip4p")
        if water:
            reference = tip_refs[int(cell[5:])]
        cell_rows = []
        for seed in range(2000, 2012):
            path = runs / cell / f"s{seed}.out"
            if not path.is_file():
                print(f"MISSING {path}")
                continue
            fields = parse_out(path)
            row = {name: fields[name] for name in COLUMNS}
            row["system"] = cell
            rows.append(row)
            if water:
                symbols, coords, _ = read_xyz(runs / cell / f"s{seed}.xyz")
            else:
                coords = read_best(runs / cell / f"s{seed}.best")
                symbols = [element] * len(coords)
            scale, groups = point_groups(symbols, coords)
            structures.append(
                {
                    "system": cell,
                    "seed": seed,
                    "best": row["best"],
                    "hit": row["hit"],
                    "gap_to_reference": f"{float(row['best']) - reference:.8f}",
                    "nn_median": f"{scale:.5f}",
                    "pg_tol_0.01": groups[0],
                    "pg_tol_0.05": groups[1],
                    "pg_tol_0.10": groups[2],
                }
            )
            cell_rows.append((float(row["best"]), seed, row, symbols, coords, groups))
        if not cell_rows:
            continue
        cell_rows.sort(key=lambda item: (item[0], item[1]))
        best, seed, row, symbols, coords, groups = cell_rows[0]
        units = "kJ/mol angstrom" if water else ("eV angstrom" if element == "Au" else "reduced units")
        comment = (
            f"{cell} anneal Config recommended seed={seed} energy={best:.8f} reference={reference:.8f} "
            f"gap={best - reference:.8f} hit={row['hit']} point_group(tol 0.01/0.05/0.10 x nn)={'/'.join(groups)} "
            f"units={units} commit=4e20e6b39bd5741df08974f1fcef6421b45bba07"
        )
        with (out / "xyz" / f"{cell}.xyz").open("w") as handle:
            handle.write(f"{len(symbols)}\n{comment}\n")
            for symbol, point in zip(symbols, coords):
                handle.write(f"{symbol} {point[0]:.10f} {point[1]:.10f} {point[2]:.10f}\n")
        hits = [r for _, _, r, *_ in cell_rows if r["hit"] == "true"]
        evals = sorted(float(r["evals_to_hit"]) for _, _, r, *_ in cell_rows)
        cells.append(
            {
                "system": cell,
                "runs": len(cell_rows),
                "hits": len(hits),
                "stored_hits": stored_hits,
                "agrees_with_stored": str(len(hits) == stored_hits and len(cell_rows) == 12).lower(),
                "budget": row["budget"],
                "median_evals_to_hit": f"{statistics.median(evals):.1f}",
                "stored_median_evals": stored_median,
                "reference": f"{reference:.8f}",
                "lowest": f"{best:.8f}",
                "lowest_seed": seed,
                "gap": f"{best - reference:.8f}",
                "pg_tol_0.01": groups[0],
                "pg_tol_0.05": groups[1],
                "pg_tol_0.10": groups[2],
            }
        )

    def dump(name, table):
        with (out / name).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)

    dump("rows.csv", rows)
    dump("cells.csv", cells)
    dump("structures.csv", structures)
    for cell in cells:
        print(cell)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
