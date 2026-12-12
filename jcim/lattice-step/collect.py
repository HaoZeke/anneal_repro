#!/usr/bin/env python3
"""Collect the runs with the stall-time lattice body switched on and off.

    collect.py OUT_DIR > lattice_step_rows.csv

OUT_DIR holds on_<system>_<seed>.txt and off_<system>_<seed>.txt, the output
of the drivers, and libnoprobe_<system>_<seed>.stdout from h2h_seed.
"""
import csv
import re
import sys
from pathlib import Path

REF = {"lj38": -173.928427, "lj75": -397.492331}
BUDGET = {"lj38": 400000, "lj75": 4000000}
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["system", "code", "seed", "budget", "hit", "evals_to_hit", "charged", "best"])
root = Path(sys.argv[1])
for path in sorted(root.glob("o[nf]*_*.txt")):
    arm, system, seed = path.stem.split("_")
    row = next(csv.DictReader(path.open()))
    hit = row["hit"] == "true"
    out.writerow([system, f"step_{arm}", seed, row["budget"], int(hit),
                  row["evals_to_hit"] if hit else row["budget"], row["charged"], row["best"]])
for path in sorted(root.glob("libnoprobe_*.stdout")):
    _, system, seed = path.stem.split("_")
    text = path.read_text()
    field = {k: v for k, v in re.findall(r"^(\w+): (\S+)$", text, re.M)}
    hit = float(field["best"]) <= REF[system] + 1e-3
    out.writerow([system, "lib_step_off", seed, BUDGET[system], int(hit),
                  field["calls"] if hit else BUDGET[system], field["charged"], field["best"]])
