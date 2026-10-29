#!/usr/bin/env python3
"""Write pending and cannot-run rows for the v4.5 competitor table.

A configured cell with no status.json is pending. A cell that has no
potential, no start, or no call-capped driver is cannot-run, and the reason
is the one this probe measured. No hit rate is invented.
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# method, system, first seed, count, budget
CONFIGURED = (
    ("ase_mh", "lj38", 2000, 72, 400_000),
    ("agox", "lj38", 2000, 72, 400_000),
    ("ase_mh", "lj98", 2000, 48, 4_000_000),
    ("agox", "lj98", 2000, 48, 4_000_000),
    ("ase_mh", "h2o6_pbe", 0, 32, 4_000),
    ("agox", "h2o6_pbe", 0, 32, 4_000),
    ("ase_mh", "h2o6_petmad", 0, 32, 4_000),
    ("agox", "h2o6_petmad", 0, 32, 4_000),
)

SC_COMMIT = "789f19c87e53216ab31f854d1cc6157dce943faa"
SC_REPO = "https://github.com/TheochemUI/rgpot"
SC_FILE = "CppCore/rgpot/SuttonChen/SuttonChenPot.cc"
DEPOSITED = "d9a1b24be6afd46ab4b904081ea77abb1d018bf3"
PENDING_BUNDLE_BASE = "739c3991ef253d06a954cfc1628a5190618e04c8"


def _ranges(seeds: list[int]) -> str:
    if not seeds:
        return ""
    ordered = sorted(seeds)
    chunks: list[str] = []
    start = previous = ordered[0]
    for seed in ordered[1:]:
        if seed == previous + 1:
            previous = seed
            continue
        chunks.append(str(start) if start == previous else f"{start}-{previous}")
        start = previous = seed
    chunks.append(str(start) if start == previous else f"{start}-{previous}")
    return ",".join(chunks)


def _pending_rows() -> tuple[list[str], int, int]:
    rows = []
    total = 0
    for method, system, first, count, budget in CONFIGURED:
        missing = []
        for seed in range(first, first + count):
            path = ROOT / "results" / "competitors" / method / system / f"seed-{seed}" / "status.json"
            if not path.is_file():
                missing.append(seed)
        if not missing:
            continue
        total += len(missing)
        rows.append(
            f"| {method} | {system} | {budget} | {_ranges(missing)} | {len(missing)} | pending |"
        )
    pt = (
        ("ase_mh", "Pt38", 400_000, 72),
        ("ase_mh", "Pt75", 4_000_000, 48),
        ("agox", "Pt38", 400_000, 72),
        ("agox", "Pt75", 4_000_000, 48),
    )
    pt_count = 0
    for method, system, budget, count in pt:
        pt_count += count
        rows.append(
            f"| {method} | {system} | {budget} | not configured in this bundle | {count} | pending |"
        )
    return rows, total, pt_count


def _cannot_run() -> list[str]:
    gmin = Path("results/bin/GMIN")
    gmin_reason = (
        "results/bin/GMIN is the OptBench Lennard-Jones binary (wales-27058). "
        "It has no Sutton-Chen, PBE, PET-MAD, or water potential."
    )
    if not gmin.is_file():
        gmin_reason = "results/bin/GMIN is not in this tree."
    deposited = (
        f"The deposited reference-minima build is commit {DEPOSITED}. "
        "resources/anneal-repro-inputs/reference-minima/build.sh requires its "
        "third argument, SC_ROOT, to be that commit. It compiles "
        "CppCore/rgpot/SuttonChen/SuttonChenPot.cc, SuttonChenScales.cc, "
        "nlist/MinimumImage.cpp, simd/exact_fma_hw.cc, simd/exp.cc, and "
        "src/sc_minima.cc, and links only the sc_minima binary. "
        "sc_minima main returns usage unless argc is 4: pt38, pt75, out_dir. "
        "relax() calls rgpot_sutton_chen_force in a loop of at most 20000 "
        "iterations and stops when the maximum absolute force is below 1e-8 "
        "or the step underflows. There is no seed argument and no force-call "
        "budget, so that binary cannot start a seeded search and cannot stop "
        "at 400000 or 4000000 calls."
    )
    pin = (
        f"Sutton-Chen pin 789f19c8 is commit {SC_COMMIT} of {SC_REPO}. "
        f"The potential file at that commit is {SC_FILE}."
    )
    heptamer = (
        "No water-heptamer potential, start geometry, reference minimum, or "
        "seed table is in this tree. anneal/examples/pt111_heptamer.rs is a "
        "Morse Pt(111) slab, not water."
    )
    rows = [
        f"| gmin | Pt38 | 400000 | 72 | {pin} {deposited} {gmin_reason} |",
        f"| gmin | Pt75 | 4000000 | 48 | {pin} {deposited} {gmin_reason} |",
        f"| gmin | PBE water hexamer | 4000 | 32 | {gmin_reason} |",
        f"| gmin | PET-MAD water hexamer | 4000 | 32 | {gmin_reason} |",
        f"| gmin | water heptamer |  |  | {heptamer} |",
        f"| ase_mh | water heptamer |  |  | {heptamer} |",
        f"| agox | water heptamer |  |  | {heptamer} |",
    ]
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pending, count, pt_count = _pending_rows()
    pin = (
        f"Sutton-Chen pin 789f19c8 is commit {SC_COMMIT} of {SC_REPO}. "
        f"The potential file at that commit is {SC_FILE}."
    )
    lines = [
        "# Cells that are pending or cannot run",
        "",
        "A configured cell is either a status.json or a pending row below. "
        "Cannot-run rows have no hit, call count, wall, or PAR-2.",
        "",
        f"Pending configured cells: {count}.",
        f"Pending Pt38 and Pt75 ASE minima hopping and AGOX cells: {pt_count}.",
        "",
        f"{pin} ASE minima hopping and AGOX for Pt38 and Pt75 are pending a "
        f"separate thin bundle based on {PENDING_BUNDLE_BASE} that adds the "
        "Sutton-Chen ASE bridge and those rules. This bundle does not add that "
        "bridge. The deposited reference-minima build is commit "
        f"{DEPOSITED}. resources/anneal-repro-inputs/reference-minima/build.sh "
        "requires its third argument, SC_ROOT, to be that commit. It compiles "
        "CppCore/rgpot/SuttonChen/SuttonChenPot.cc, SuttonChenScales.cc, "
        "nlist/MinimumImage.cpp, simd/exact_fma_hw.cc, simd/exp.cc, and "
        "src/sc_minima.cc, and links only the sc_minima binary. sc_minima main "
        "returns usage unless argc is 4: pt38, pt75, out_dir. relax() calls "
        "rgpot_sutton_chen_force in a loop of at most 20000 iterations and "
        "stops when the maximum absolute force is below 1e-8 or the step "
        "underflows. There is no seed argument and no force-call budget, so "
        "that binary cannot start a seeded search and cannot stop at 400000 "
        "or 4000000 calls.",
        "",
        "## Pending",
        "",
        "| Method | System | Cap | Seeds | Count | Mark |",
        "| --- | --- | ---: | --- | ---: | --- |",
        *(pending or ["|  |  |  |  | 0 | pending |"]),
        "",
        "## Cannot run",
        "",
        "| Method | Class | Cap | Seeds | Reason |",
        "| --- | --- | ---: | ---: | --- |",
        *_cannot_run(),
        "",
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
