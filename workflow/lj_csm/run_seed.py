"""One Lennard-Jones seed through cluster_search::search.

The binary is lj_board. One process, one thread. The row is the binary's
CSV line plus the machine class. hw.json is written beside it.
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path

from workflow.lj_csm.hardware import write_hw

HEADER = (
    "seed,n,arm,budget,best,hit,force_count,force_to_hit,"
    "wall_seconds,config_digest,reference,tolerance,path,machine_class"
)


def run_seed(
    binary: Path,
    n: int,
    arm: str,
    seed: int,
    budget: int,
    csv_path: Path,
    hw_path: Path,
    paper_cpu_model: int,
) -> None:
    env = os.environ.copy()
    env["RAYON_NUM_THREADS"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    completed = subprocess.run(
        [str(binary), str(n), arm, str(seed), str(budget)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if completed.returncode != 0:
        sys.stderr.write(completed.stderr)
        raise SystemExit(completed.returncode or 1)
    line = completed.stdout.strip()
    fields = next(csv.reader([line]))
    if len(fields) != 13:
        raise SystemExit(f"lj_board returned {len(fields)} fields, expected 13")
    hardware = write_hw(hw_path, paper_cpu_model)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(HEADER + "\n")
        handle.write(",".join(fields + [str(hardware["machine_class"])]) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--hw", type=Path, required=True)
    parser.add_argument("--paper-cpu-model", type=int, default=173)
    args = parser.parse_args()
    run_seed(
        args.binary,
        args.n,
        args.arm,
        args.seed,
        args.budget,
        args.csv,
        args.hw,
        args.paper_cpu_model,
    )


if __name__ == "__main__":
    main()
