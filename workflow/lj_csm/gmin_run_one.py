#!/usr/bin/env python3
"""One OptBench GMIN start, capped at the board's potential-call budget.

EDIFF in the data file is 0.001 so the target window matches the board.
MAX_NPCALL is that budget. A hit is the first saved energy at or below the
deposited reference plus 0.001.
"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REFS = {38: -173.928427, 55: -279.248470, 75: -397.492331, 98: -543.665361, 150: -893.310258}
TOL = 0.001
GMIN = os.environ.get("GMIN_BIN", "<tmp>/gmin-2014/wales/GMIN/bin/GMIN")
ROOT = Path("<tmp>/gmin-work")


def coords_from(spec: str, dest: Path) -> None:
    if spec.startswith("xyz:"):
        lines = Path(spec[4:]).read_text().splitlines()
        out = []
        for line in lines[2:]:
            parts = line.split()
            if len(parts) >= 4:
                out.append(" ".join(parts[1:4]))
        dest.write_text("\n".join(out) + "\n")
    else:
        shutil.copy(spec, dest)


def main() -> None:
    tag, n_s, index_s, budget_s, datafile, coordspec = sys.argv[1:7]
    n = int(n_s)
    index = int(index_s)
    budget = int(budget_s)
    row = ROOT / "rows" / f"{tag}-{index}.csv"
    if os.environ.get("GMIN_RERUN") == "1" and row.exists():
        row.unlink()
    if row.exists() and row.stat().st_size > 0:
        print(row.read_text(encoding="utf-8").strip(), flush=True)
        return
    work = ROOT / "runs" / f"{tag}-{index}"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copy(datafile, work / "data")
    coords_from(coordspec, work / "coords")
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    started = time.perf_counter()
    # A non-empty command argument is the log path. Serial GMIN writes
    # unit 6 when that argument is absent, and the hit line is in the log.
    # No command argument. The 2014 binary writes the hit line to output
    # and logs on unit 6. Passing a name selects that name as the log and
    # is not how the audit launched GMIN.
    proc = subprocess.run(
        [GMIN],
        cwd=work,
        env=env,
        stdout=(work / "stdout").open("w"),
        stderr=(work / "stderr").open("w"),
    )
    wall = time.perf_counter() - started
    text = (work / "output").read_text(errors="replace") if (work / "output").exists() else ""
    hit_m = re.search(
        r"Target hit after\s+(\d+)\s+quenches\s+(\d+)\s+function calls\.\s+g?saveit> Energy=\s+([+-]?\d+\.\d+)",
        text,
    )
    final_m = re.search(r"Final Quench\s+\d+\s+energy=\s+([+-]?\d+\.\d+(?:[Ee][+-]?\d+)?)", text)
    calls_m = re.search(r"Number of potential calls\s+(\d+)", text)
    ref = REFS[n]
    if hit_m:
        quenches = int(hit_m.group(1))
        calls = int(hit_m.group(2))
        best = float(hit_m.group(3))
    else:
        quenches = -1
        calls = int(calls_m.group(1)) if calls_m else -1
        best = float(final_m.group(1)) if final_m else float("nan")
    hit = int(best <= ref + TOL)
    force_to_hit = str(calls) if hit and calls >= 0 else ""
    row.parent.mkdir(parents=True, exist_ok=True)
    line = (
        f"{index},{n},{tag},{budget},{best:.6f},{hit},{calls},{force_to_hit},{wall:.6f},"
        f"{ref:.6f},{TOL},gmin,{quenches},{proc.returncode}\n"
    )
    tmp = row.with_suffix(".csv.tmp")
    tmp.write_text(line)
    tmp.replace(row)
    print(line.strip(), flush=True)


if __name__ == "__main__":
    main()
