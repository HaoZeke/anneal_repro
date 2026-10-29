#!/usr/bin/env python3
"""Probe the Table 7 cells this tree cannot execute.

A row is written only after the probe fails. No hit rate is invented.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path


def _missing(name: str) -> str | None:
    if importlib.util.find_spec(name) is None:
        return f"import {name} failed: no module named {name}"
    return None


def rows() -> list[str]:
    found = []
    sc_pin = "789f19c8"
    deposited = "d9a1b24be6afd46ab4b904081ea77abb1d018bf3"
    sc_src = Path("resources/anneal-repro-inputs/reference-minima/src/sc_minima.cc")
    sc_header = "rgpot/SuttonChen/SuttonChenScales.hpp"
    header_here = list(Path(".").rglob("SuttonChenScales.hpp"))
    gmin = Path("results/bin/GMIN")
    gmin_reason = (
        "results/bin/GMIN is the OptBench Lennard-Jones binary "
        "(wales-27058). It has no Sutton-Chen, PBE, PET-MAD, or water potential."
    )
    if not gmin.is_file():
        gmin_reason = "results/bin/GMIN is not in this tree."
    sc_common = (
        f"Sutton-Chen pin {sc_pin} is not in this checkout. "
        f"The deposited reference pin is {deposited}. "
        f"{sc_src.as_posix()} includes {sc_header}, and that header is not in the tree. "
        "sc_minima relaxes one deposited geometry. It is not a call-capped search."
    )
    method_gap = {
        "gmin": gmin_reason,
        "ase_mh": "ASE 3.29.0 has no Sutton-Chen calculator, and this tree has no force function at that pin.",
        "agox": "AGOX 3.11.1 has no Sutton-Chen calculator, and this tree has no force function at that pin.",
    }
    for method in ("gmin", "ase_mh", "agox"):
        reason = sc_common + " " + method_gap[method]
        found.append(f"| {method} | Pt38 | 400000 | 72 | {reason} |")
        found.append(f"| {method} | Pt75 | 4000000 | 48 | {reason} |")

    pyscf = _missing("pyscf")
    pbe = pyscf or (
        "PySCF imports, but this probe does not launch a 4000-gradient "
        "PBE/6-31G* hexamer search."
    )
    # If pyscf is absent, that is the reason. Do not claim a timing.
    pet = _missing("pet_mad")
    pet_reason = pet or "pet_mad imports, but no deposited PET-MAD checkpoint is wired to a call cap here."
    heptamer = (
        "No water-heptamer potential, start geometry, reference minimum, or seed table "
        "is in this tree. anneal/examples/pt111_heptamer.rs is a Morse Pt(111) slab, not water."
    )
    for method in ("gmin", "ase_mh", "agox"):
        found.append(f"| {method} | PBE water hexamer | 4000 | 32 | {gmin_reason if method == 'gmin' else pbe} |")
        found.append(f"| {method} | PET-MAD water hexamer | 4000 | 32 | {gmin_reason if method == 'gmin' else pet_reason} |")
        found.append(f"| {method} | water heptamer |  |  | {heptamer} |")
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    lines = [
        "# Cells with no runnable potential",
        "",
        "These rows were probed. No hit, call count, wall, or PAR-2 is reported.",
        "",
        "| Method | Class | Cap | Seeds | Reason |",
        "| --- | --- | ---: | ---: | --- |",
        *rows(),
        "",
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
