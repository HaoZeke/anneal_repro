"""Item 4: ASE rows and per-cell summary.

Usage: collect_ase.py SCRATCH_ROOT

Reads results/ase/<system>/<arm>/s<seed>.out, writes results/item4/ase_rows.csv
and results/item4/ase_summary.csv. A miss counts as the budget in the median
(the rule of the existing rows). Medians are type 7.
"""

import csv
import statistics
import sys
from pathlib import Path


def main() -> int:
    root = Path(sys.argv[1])
    out = root / "results" / "item4"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for system in ("lj38", "lj75", "lj98"):
        for arm in ("ase_bh", "ase_mh"):
            for seed in range(2000, 2012):
                path = root / "results" / "ase" / system / arm / f"s{seed}.out"
                if not path.is_file():
                    print(f"MISSING {path}")
                    continue
                lines = path.read_text().splitlines()
                found = False
                for index, line in enumerate(lines):
                    if line.startswith("system,code,seed"):
                        rows.append(dict(zip(line.split(","), lines[index + 1].split(","))))
                        found = True
                if not found:
                    print(f"NO ROW {path}: {lines[-3:]}")
    with (out / "ase_rows.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = []
    for system in ("lj38", "lj75", "lj98"):
        for arm in ("ase_bh", "ase_mh"):
            group = [r for r in rows if r["system"] == system and r["code"] == arm]
            if not group:
                continue
            best = sorted(float(r["best"]) for r in group)
            summary.append(
                {
                    "system": system,
                    "code": arm,
                    "runs": len(group),
                    "hits": sum(r["hit"] == "true" for r in group),
                    "budget": group[0]["budget"],
                    "median_evals_to_hit": f"{statistics.median(float(r['evals_to_hit']) for r in group):.1f}",
                    "median_charged": f"{statistics.median(float(r['charged']) for r in group):.1f}",
                    "stopped_by_wall": sum(r["stop"] == "wall" for r in group),
                    "cap_s": group[0]["cap_s"],
                    "lowest_best": f"{best[0]:.8f}",
                    "median_best": f"{statistics.median(best):.8f}",
                    "median_wall_s": f"{statistics.median(float(r['wall_s']) for r in group):.3f}",
                }
            )
            print(summary[-1])
    with (out / "ase_summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
