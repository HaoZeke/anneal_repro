"""Item 2: distinct minima per run from the quench dumps.

Usage: summarize_minima.py SCRATCH_ROOT

Reads results/runs/{minima-rec,minima-bh,landfold}/<cell>/s<seed>.min.
minima-* rows are `charged step_cap evals energy gmax [x1 y1 z1 ...]`, one per
relaxation the patched h2h_gmin_proof ran (screens included; coordinates only
when gmax <= 1e-2). A row counts as a minimum when gmax <= GMAX (1e-3, the
tolerance slab_random_relax and the drivers use for a converged quench).
landfold rows are `energy x1 y1 z1 ...` (examples/landfold_campaign.rs), one
per validated quench.

Two quenches are the same minimum when their energies, sorted, differ by
at most the tolerance from the previous one (single linkage on the energy
alone; no geometry test, so mirror images and accidental degeneracies
merge). Counts are given at 1e-6, 1e-5 and 1e-4; the distinct list is
written at 1e-5, one row per minimum: `energy visits first_charged x1 ...`
with the lowest-energy member as representative (first_charged is -1 for
landfold, which does not record it).
"""

import csv
import sys
from pathlib import Path

import numpy as np

TOLS = (1e-6, 1e-5, 1e-4)
GMAX = 1e-3
VARIANTS = {
    "minima-rec": "h2h_gmin_proof+patch Config::recommended (stops at the hit)",
    "minima-bh": "h2h_gmin_proof+patch Config::for_cluster (stops at the hit)",
    "landfold": "landfold_campaign recommended (no stop, own start and relaxer)",
}
REFERENCE = {"lj38": -173.928427, "lj75": -397.492331, "lj98": -543.665361}


def row_of(path: Path) -> dict:
    fields = {}
    if not path.is_file():
        return fields
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        if line.startswith("system,code,seed"):
            fields = dict(zip(line.split(","), lines[index + 1].split(",")))
    return fields


def groups(energies: np.ndarray, tol: float) -> np.ndarray:
    """Group index of each sorted energy."""
    gaps = np.diff(energies) > tol
    return np.concatenate([[0], np.cumsum(gaps)])


def main() -> int:
    root = Path(sys.argv[1])
    out = root / "results" / "item2"
    out.mkdir(parents=True, exist_ok=True)
    table = []
    for variant, description in VARIANTS.items():
        for cell in ("lj38", "lj75", "lj98"):
            for seed in (2000, 2001, 2002):
                base = root / "results" / "runs" / variant / cell / f"s{seed}"
                dump = Path(f"{base}.min")
                if not dump.is_file():
                    print(f"MISSING {dump}")
                    continue
                relaxations = 0
                if variant == "landfold":
                    data = np.loadtxt(dump, ndmin=2)
                    charged = np.full(len(data), -1.0)
                    energy, coords = data[:, 0], data[:, 1:]
                    relaxations = len(data)
                else:
                    kept = []
                    with dump.open() as handle:
                        for line in handle:
                            relaxations += 1
                            parts = line.split()
                            if len(parts) > 5 and float(parts[4]) <= GMAX:
                                kept.append(np.array([parts[0], parts[3], *parts[5:]], dtype=float))
                    data = np.vstack(kept)
                    charged, energy, coords = data[:, 0], data[:, 1], data[:, 2:]
                order = np.argsort(energy, kind="stable")
                energy, charged, coords = energy[order], charged[order], coords[order]
                counts = [int(groups(energy, tol)[-1]) + 1 for tol in TOLS]
                label = groups(energy, 1e-5)
                with (out / f"{variant}_{cell}_s{seed}.distinct.min").open("w") as handle:
                    for g in range(label[-1] + 1):
                        members = np.flatnonzero(label == g)
                        first = members[0]
                        seen = charged[members].min()
                        handle.write(f"{energy[first]:.10f} {len(members)} {int(seen)}")
                        handle.write("".join(f" {v:.8f}" for v in coords[first]))
                        handle.write("\n")
                fields = row_of(Path(f"{base}.out"))
                err = Path(f"{base}.err").read_text() if Path(f"{base}.err").is_file() else ""
                evals = fields.get("charged", "")
                best_row = fields.get("best", "")
                hit = fields.get("hit", "")
                if variant == "landfold":
                    for token in err.split():
                        if token.startswith("charged="):
                            evals = token.split("=")[1]
                        if token.startswith("best="):
                            best_row = token.split("=")[1]
                    hit = str(bool(energy[0] <= REFERENCE[cell] + 1e-3)).lower()
                table.append(
                    {
                        "system": cell,
                        "variant": variant,
                        "tool": description,
                        "seed": seed,
                        "budget": 400000 if cell == "lj38" else 4000000,
                        "evaluations": evals,
                        "hit": hit,
                        "relaxations_logged": relaxations,
                        "converged_quenches": len(energy),
                        "distinct_1e-6": counts[0],
                        "distinct_1e-5": counts[1],
                        "distinct_1e-4": counts[2],
                        "lowest_in_dump": f"{energy[0]:.8f}",
                        "best_reported": best_row,
                        "gap_to_reference": f"{energy[0] - REFERENCE[cell]:.8f}",
                        "below_reference_plus_1": int(np.sum(np.unique(label[energy <= REFERENCE[cell] + 1.0]).size)),
                        "dump_bytes": dump.stat().st_size,
                    }
                )
                print(table[-1])
    with (out / "minima_summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
