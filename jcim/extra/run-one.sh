#!/bin/bash
# run-one.sh <variant> <cell> <seed>
# One anneal run at the pinned commit under a one-core Slurm allocation.
# The command lines for `best` and `unpatched` are those of
# scripts/gmin_panel/tuned.py anneal_command() at the pinned commit, without
# taskset (the allocation is one core) and with the structure switch added.
#   best        recommended configuration, lowest structure written
#   unpatched   the unpatched driver, no extra switch (identity reference)
#   minima-rec  recommended configuration, every validated quench written
#   minima-bh   Config::for_cluster (screened basin hopping), same dump
#   landfold    examples/landfold_campaign.rs, recommended, whole budget
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
variant=$1 cell=$2 seed=$3
test -n "${SLURM_JOB_ID:-}" || { echo "run under sbatch/srun" >&2; exit 1; }
D=$S/results/runs/$variant/$cell
mkdir -p "$D"
out=$D/s$seed.out
if [[ -s $out ]] && grep -q '^exit=0$' "$out"; then exit 0; fi
for v in $(env | grep -E '^(H2H_|ANNEAL_)' | cut -d= -f1); do unset "$v"; done
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
export BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1
export OMP_DYNAMIC=FALSE MKL_DYNAMIC=FALSE OPENBLAS_DYNAMIC=FALSE
case $cell in
  lj38|au38) budget=400000 ;;
  tip4p*) budget=2000000 ;;
  *) budget=4000000 ;;
esac
U=$S/bin/unpatched P=$S/bin/patched
cd "$S/src"
case $variant:$cell in
  best:lj*)       cmd=(env H2H_BUDGET=$budget H2H_BEST=$D/s$seed.best "$P/h2h_gmin_proof" run "$cell" "$seed") ;;
  best:m*)        cmd=(env H2H_BUDGET=$budget H2H_BEST=$D/s$seed.best "$P/h2h_morse" run "$cell" "$seed") ;;
  best:au38)      cmd=(env H2H_BUDGET=$budget H2H_BEST=$D/s$seed.best "$U/h2h_metal" run "$cell" "$seed") ;;
  best:tip4p*)
    n=${cell#tip4p}
    ref=$(awk -F, -v n="$n" '$1==n {print $2}' data/tip4p_ccd.csv)
    stop=$(awk -v r="$ref" 'BEGIN {printf "%.12f", r + 0.001}')
    cmd=("$U/h2h_seed" tip4p "$n" 0 "$budget" "$seed" recommended "$stop" "$D/s$seed") ;;
  unpatched:lj*)  cmd=(env H2H_BUDGET=$budget "$U/h2h_gmin_proof" run "$cell" "$seed") ;;
  unpatched:m*)   cmd=(env H2H_BUDGET=$budget "$U/h2h_morse" run "$cell" "$seed") ;;
  minima-rec:lj*) cmd=(env H2H_BUDGET=$budget H2H_BEST=$D/s$seed.best H2H_MINIMA=$D/s$seed.min "$P/h2h_gmin_proof" run "$cell" "$seed") ;;
  minima-bh:lj*)  cmd=(env H2H_BUDGET=$budget H2H_CONFIG=for_cluster H2H_BEST=$D/s$seed.best H2H_MINIMA=$D/s$seed.min "$P/h2h_gmin_proof" run "$cell" "$seed") ;;
  landfold:lj*)   cmd=("$U/landfold_campaign" lj "${cell#lj}" recommended "$budget" "$seed" "$D/s$seed.min") ;;
  *) echo "bad $variant $cell" >&2; exit 2 ;;
esac
printf '%q ' "${cmd[@]}" >"$D/s$seed.cmd"; echo >>"$D/s$seed.cmd"
start=$(date +%s.%N)
timeout --signal=TERM --kill-after=30s 7200 "${cmd[@]}" >"$out.tmp" 2>"$D/s$seed.err"
rc=$?
echo "wall_outer_s=$(echo "$(date +%s.%N) - $start" | bc -l)" >>"$out.tmp"
echo "job=${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0} host=$(hostname)" >>"$out.tmp"
echo "exit=$rc" >>"$out.tmp"
mv "$out.tmp" "$out"
exit $rc
