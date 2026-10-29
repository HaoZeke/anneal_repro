#!/usr/bin/env python3
"""Single-point reference for the PBE and PET-MAD hexamer searches.

The reference is the lowest energy of prism, cage, and book in
workflow/molecular/isomers/gfn2, evaluated with the same calculator the
search uses. These geometries are GFN2 reoptimizations. The value is not
a relaxed minimum on PBE or PET-MAD. A search hit is an energy at or below
this single point plus 0.001 eV.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from ase import Atoms

from workflow.scripts.competitor_v45 import (
    WATER_CELL_A,
    _pet_calculator,
    _pyscf_energy_forces,
)

ISOMERS = ("prism", "cage", "book")
ROOT = Path(__file__).resolve().parents[2]
XYZ = ROOT / "workflow" / "molecular" / "isomers" / "gfn2"


def _read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text(encoding="utf-8").splitlines()
    count = int(lines[0].split()[0])
    symbols = []
    positions = []
    for line in lines[2 : 2 + count]:
        parts = line.split()
        symbols.append(parts[0])
        positions.append([float(parts[1]), float(parts[2]), float(parts[3])])
    if len(symbols) != count:
        raise SystemExit(f"{path} declared {count} atoms")
    return symbols, np.asarray(positions, dtype=float)


def _energy(system: str, symbols: list[str], positions: np.ndarray) -> float:
    atoms = Atoms(
        symbols=symbols,
        positions=positions,
        cell=[WATER_CELL_A, WATER_CELL_A, WATER_CELL_A],
        pbc=False,
    )
    if system == "h2o6_pbe":
        energy, _forces = _pyscf_energy_forces(atoms)
        return float(energy)
    if system == "h2o6_petmad":
        atoms.calc = _pet_calculator()
        return float(atoms.get_potential_energy())
    raise SystemExit(f"unknown system {system}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = {
        "note": (
            "Lowest single-point energy of prism, cage, and book. "
            "The files are GFN2 reoptimizations, not minima of this calculator. "
            "Hit tolerance is 0.001 eV."
        ),
        "systems": {},
    }
    for system in ("h2o6_pbe", "h2o6_petmad"):
        isomers = {}
        for name in ISOMERS:
            symbols, positions = _read_xyz(XYZ / f"{name}.xyz")
            isomers[name] = f"{_energy(system, symbols, positions):.6f}"
        lowest = min(isomers.values(), key=lambda value: float(value))
        report["systems"][system] = {
            "isomers_eV": isomers,
            "note": report["note"],
            "reference": lowest,
            "source": "workflow/molecular/isomers/gfn2",
        }
    # cells.py reads document[system]["reference"] at the top level.
    flat = {system: report["systems"][system] for system in report["systems"]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(flat, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(flat, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
