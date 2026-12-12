#!/bin/bash
# One cell of the tuned panel under a one-core Slurm allocation.
# Mirrors the inside.sh that scripts/gmin_panel/enter_tuned.sh writes, without
# the UTS namespace and without taskset -c 0. Usage: run-cell.sh <cell>
set -euo pipefail
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
cell=$1
CELL=$C/cells/$cell
test -n "${SLURM_JOB_ID:-}" || { echo "run under sbatch/srun" >&2; exit 1; }
# Array 42320 was submitted as the resume pass of the tuned arm. It holds an
# earlier queue position than anything submitted later, so it was repurposed
# to run the GMIN default-input arm (the node's queue would not start a later
# array before the evening). Its batch script only calls this file.
if [[ ${SLURM_ARRAY_JOB_ID:-} == 42320 ]]; then exec bash "$C/run-default.sh" "$cell"; fi
test -d "$CELL/root/.git" -o -f "$CELL/root/.git" || { echo "missing worktree $CELL/root" >&2; exit 1; }
mkdir -p "$CELL/home" "$CELL/scratch" "$CELL/work" "$CELL/logs"
echo "cell=$cell job=$SLURM_JOB_ID host=$(hostname) affinity=$(taskset -cp $$ | sed 's/.*: //') start=$(date -u +%FT%TZ)"
export HOME=$CELL/home
export TMPDIR=$CELL/scratch
export BIN=$C/work/bin
export ANNEAL=$C/src
export ROOT=$CELL/root
export WORK=$CELL/work
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
export BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1
export OMP_THREAD_LIMIT=1 GOTO_NUM_THREADS=1 MKL_DOMAIN_NUM_THREADS=1
export OMP_DYNAMIC=FALSE MKL_DYNAMIC=FALSE OPENBLAS_DYNAMIC=FALSE
if [[ -x $BIN/GMIN ]] && grep -q '^gmin_binary_sha256=' "$C/build-record.txt"; then
  # JCIM_AA=1 runs only the same-binary noise block, after every cell is done.
  if [[ ${JCIM_AA:-0} == 1 ]]; then modes=(--aa); marker=DONE-aa; else modes=(--tune --eval); marker=DONE-gmin; fi
else
  export TUNED_ANNEAL_ONLY=1
  modes=(--eval); marker=DONE
fi
echo "modes=${modes[*]} anneal_only=${TUNED_ANNEAL_ONLY:-0}"
if [[ -e $CELL/$marker ]]; then echo "cell=$cell already has $marker; nothing to do"; exit 0; fi
cd "$ROOT"
/usr/bin/python3 -u "$C/harness/scripts/gmin_panel/tuned.py" \
  --root "$ROOT" --bin "$BIN" --anneal "$ANNEAL" --work "$WORK" \
  --logs "$CELL/logs" --build "$C/build-record.txt" --rows "$CELL/rows.csv" \
  --system "$cell" "${modes[@]}"
echo "cell=$cell end=$(date -u +%FT%TZ) memory_peak_bytes=$(cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.peak 2>/dev/null || cat /sys/fs/cgroup$(dirname $(cut -d: -f3 /proc/self/cgroup))/memory.peak 2>/dev/null || echo unknown)"
touch "$CELL/$marker"
