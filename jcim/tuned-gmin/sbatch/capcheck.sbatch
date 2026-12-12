#!/bin/bash
#SBATCH -J jcim-capcheck
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=400M
#SBATCH -t 00:30:00
#SBATCH -o $CAMPAIGN/slurm-logs/capcheck-%j.out
# Evaluation-cap check and an untuned default-input sanity run on LJ38.
# Seeds 9000-9003 are in neither the tuning nor the evaluation set.
set -euo pipefail
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
BIN=$C/work/bin
W=$C/capcheck
mkdir -p "$W"; cd "$W"
/usr/bin/python3 - "$C" > default-lj38.data <<'PY'
import sys
sys.path.insert(0, sys.argv[1] + "/harness/scripts/gmin_panel")
import tuned
from pathlib import Path
cell = tuned.cell_map(Path(sys.argv[1]) / "src")["lj38"]
sys.stdout.write(tuned.render(cell, tuned.grid(cell)[13]))
PY
cat default-lj38.data
run() { # run <seed> <budget>
  rm -f coords data row.txt
  "$BIN/h2h_gmin_proof" coords lj38 "$1" "$W/coords"
  cp default-lj38.data data; printf 'RANSEED %s\n' "$1" >> data
  H2H_BUDGET=$2 H2H_SYSTEM=lj38 H2H_SEED=$1 H2H_TARGET=-173.928427000000 H2H_TOL=0.001 H2H_ROW="$W/row.txt" \
    timeout 600 "$BIN/GMIN" > "gmin-$1-$2.out" 2>&1 || echo "exit=$?"
  echo "seed=$1 budget=$2: $(cat row.txt 2>/dev/null || tail -3 "gmin-$1-$2.out")"
}
for b in 1000 2000 5000; do run 9000 $b; done
for s in 9000 9001 9002 9003 9004 9005; do run $s 400000; done
echo "memory_peak_bytes=$(cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.peak 2>/dev/null || cat /sys/fs/cgroup$(dirname $(cut -d: -f3 /proc/self/cgroup))/memory.peak)"
