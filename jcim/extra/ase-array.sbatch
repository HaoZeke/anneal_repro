#!/bin/bash
#SBATCH -J jr-ase
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=1200M
#SBATCH -t 01:30:00
#SBATCH -o /path/to/campaign/logs/ase-%A_%a.out
# Array index N is line N of ase-tasks.txt: "<system> <arm> <first seed> <last seed> <cap_s>".
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
read -r system arm first last cap < <(sed -n "${SLURM_ARRAY_TASK_ID}p" "$S/sbatch/${ASE_TASKS:-ase-tasks.txt}")
echo "task=$SLURM_ARRAY_TASK_ID $system $arm $first-$last cap=$cap host=$(hostname) start=$(date -u +%FT%TZ)"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1 BLIS_NUM_THREADS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export UV_CACHE_DIR=$S/work/uv-cache NUMBA_CACHE_DIR=$S/work/numba-cache
export UV_PYTHON_INSTALL_DIR=$S/work/uv-python
mkdir -p "$S/results/ase/$system/$arm" "$S/work/ase"
fail=0
for seed in $(seq "$first" "$last"); do
  out=$S/results/ase/$system/$arm/s$seed.out
  if [[ -s $out ]] && grep -q '^exit=0$' "$out"; then continue; fi
  work=$S/work/ase/$system-$arm-$seed
  cd "$S"
  "$HOME/.local/bin/uv" run --no-project --python 3.12 \
    --with ase==3.29.0 --with numba --with numpy --with scipy \
    python "$S/sbatch/ase_wrap.py" "$S/src" "$system" "$arm" "$seed" "$cap" "$work" \
    >"$out.tmp" 2>"$S/results/ase/$system/$arm/s$seed.err"
  rc=$?
  echo "job=${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}" >>"$out.tmp"
  echo "exit=$rc" >>"$out.tmp"
  mv "$out.tmp" "$out"
  [[ $rc == 0 ]] || { echo "FAILED $system $arm $seed"; fail=1; }
  if [[ $arm == ase_mh && -d $work ]]; then
    # Minima hopping writes one md and one qn trajectory per step. Keep the
    # hop log and the minima; move the per-step trajectories to the trash.
    ls "$work" | wc -l
    du -sh "$work"
    find "$work" -maxdepth 1 \( -name 'md*.traj' -o -name 'qn*.traj' \) -print0 | xargs -0 -r "$HOME/.local/bin/rtrash" -f
    du -sh "$work"
  fi
done
git -C "$S/src" status --porcelain | wc -l
echo "end=$(date -u +%FT%TZ)"
exit $fail
