"""Item 3: slab rows, agreement counts and extended XYZ files.

Usage: collect_slab.py SCRATCH_ROOT

Reads results/slab/<case>/<arm>/seed_<k>.out and best_slab_eindir_s<k>.xyz,
writes results/item3/slab_rows.csv, results/item3/slab_summary.csv and
results/item3/extxyz/<case>_<arm>.extxyz (lowest seed of the arm; lattice
and the fixed-atom flags are read from the .con fixture).
Seeds "agree" when their best energy is within 1e-4 eV of the lowest of the
arm (the tolerance slab_random_relax uses for one basin); the count within
1e-3 eV is given as well.
"""

import csv
import re
import sys
from pathlib import Path

CASES = {
    "cu100_h2": ("cuh2_fcc_slab.con", 2500),
    "cu111_h6": ("cuh2_fcc_slab_h6.con", 5000),
}
SEED = re.compile(
    r"seed (\d+): best (\S+) eV\s+hops (\d+)\s+charged (\d+)\s+basins (\d+)\s+converged (\d+)/(\d+)"
)
VERIFY = re.compile(r"verify e=(\S+) \|g\|_mobile=(\S+)")


def read_con(path: Path):
    lines = path.read_text().splitlines()
    cell = [float(v) for v in lines[2].split()]
    counts = [int(v) for v in lines[7].split()]
    fixed = []
    index = 9
    for count in counts:
        index += 2
        for line in lines[index : index + count]:
            fixed.append(int(line.split()[3]))
        index += count
    return cell, fixed


def main() -> int:
    root = Path(sys.argv[1])
    out = root / "results" / "item3"
    (out / "extxyz").mkdir(parents=True, exist_ok=True)
    rows, summary = [], []
    for case, (con, budget) in CASES.items():
        cell, fixed = read_con(root / "src" / "examples" / "fixtures" / con)
        for arm in ("recommended", "plain"):
            directory = root / "results" / "slab" / case / arm
            arm_rows = []
            for seed in range(8):
                path = directory / f"seed_{seed}.out"
                if not path.is_file():
                    print(f"MISSING {path}")
                    continue
                text = path.read_text()
                match = SEED.search(text)
                if not match:
                    print(f"NO ROW {path}: {text[-300:]}")
                    continue
                verify = VERIFY.search(text)
                arm_rows.append(
                    {
                        "case": case,
                        "arm": arm,
                        "seed": seed,
                        "budget": budget,
                        "best_eV": match.group(2),
                        "charged": match.group(4),
                        "hops": match.group(3),
                        "basins": match.group(5),
                        "converged": f"{match.group(6)}/{match.group(7)}",
                        "verify_eV": verify.group(1) if verify else "",
                        "verify_gmax": verify.group(2) if verify else "",
                    }
                )
            if not arm_rows:
                continue
            rows.extend(arm_rows)
            energies = [float(r["best_eV"]) for r in arm_rows]
            low = min(energies)
            winner = min(arm_rows, key=lambda r: (float(r["best_eV"]), r["seed"]))
            xyz = (directory / f"best_slab_eindir_s{winner['seed']}.xyz").read_text().splitlines()
            n = int(xyz[0])
            lattice = f"{cell[0]:.10f} 0 0 0 {cell[1]:.10f} 0 0 0 {cell[2]:.10f}"
            with (out / "extxyz" / f"{case}_{arm}.extxyz").open("w") as handle:
                handle.write(f"{n}\n")
                handle.write(
                    f'Lattice="{lattice}" Properties=species:S:1:pos:R:3:fixed:I:1 pbc="T T T" '
                    f'energy={winner["best_eV"]} case={case} arm={arm} seed={winner["seed"]} budget={budget} '
                    f"commit=4e20e6b39bd5741df08974f1fcef6421b45bba07\n"
                )
                for line, flag in zip(xyz[2 : 2 + n], fixed):
                    handle.write(f"{line} {flag}\n")
            summary.append(
                {
                    "case": case,
                    "arm": arm,
                    "seeds": len(arm_rows),
                    "budget": budget,
                    "lowest_eV": f"{low:.6f}",
                    "highest_eV": f"{max(energies):.6f}",
                    "agree_1e-4": sum(e - low <= 1e-4 for e in energies),
                    "agree_1e-3": sum(e - low <= 1e-3 for e in energies),
                    "total_charged": sum(int(r["charged"]) for r in arm_rows),
                    "lowest_seed": winner["seed"],
                }
            )
            print(summary[-1])
        relax = root / "results" / "slab" / case / "random_relax" / "seed_0.out"
        if relax.is_file():
            for line in relax.read_text().splitlines():
                if line.startswith(("SUMMARY", "distinct_minima", "lowest")):
                    print(case, "random_relax", line)
    for name, table in (("slab_rows.csv", rows), ("slab_summary.csv", summary)):
        with (out / name).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
