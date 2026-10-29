"""One OptBench GMIN start, scored by the handoff script.

The script itself is unchanged. This wrapper records hw.json, copies the
row into the campaign tree, and drops the GMIN work directory.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from workflow.lj_csm.hardware import write_hw

ROOT = Path("<tmp>/gmin-work")
HEADER = (
    "index,n,tag,budget,best,hit,force_count,force_to_hit,wall_seconds,"
    "reference,tolerance,path,quenches,return_code,machine_class"
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--index", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--coords", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--hw", type=Path, required=True)
    parser.add_argument("--paper-cpu-model", type=int, default=173)
    args = parser.parse_args()
    completed = subprocess.run(
        [
            sys.executable,
            str(args.script),
            args.tag,
            str(args.n),
            str(args.index),
            str(args.budget),
            str(args.data),
            str(args.coords),
        ],
        check=False,
    )
    if completed.returncode != 0:
        raise SystemExit(completed.returncode or 1)
    row = ROOT / "rows" / f"{args.tag}-{args.index}.csv"
    line = row.read_text(encoding="utf-8").strip()
    hardware = write_hw(args.hw, args.paper_cpu_model)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    args.csv.write_text(HEADER + "\n" + line + f",{hardware['machine_class']}\n", encoding="utf-8")
    work = ROOT / "runs" / f"{args.tag}-{args.index}"
    if work.exists():
        import shutil

        shutil.rmtree(work)


if __name__ == "__main__":
    main()
