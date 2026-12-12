#!/bin/bash
#SBATCH -J jr-slab
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=1500M
#SBATCH -t 02:00:00
#SBATCH -o /path/to/campaign/logs/run-slab-%j.out
# Seeds 0-7, one process per seed, as scripts/run_cuh2_fcc_rec.sh (Cu(100)+H2,
# budget 2500) and scripts/terra_measure_slab_h6.sh (Cu(111)+6H, budget 5000,
# plain, recommended, random relaxation at 8 x budget) do it.
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
BIN=$S/bin/slab
export RGPOT_CUH2_LIBRARY=$S/engines/librgpot_cuh2.so
export POTENTIAL_LIBRARY=$RGPOT_CUH2_LIBRARY
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
unset TWO_PHASE_KAPPA TWO_PHASE_MU TWO_PHASE_BETA TARGET_ENERGY ANNEAL_SLAB_ARM ANNEAL_SOAP_MODE HISTORY_REPLICAS BANK_RPC BANK_SHARING
sha256sum "$BIN"/* "$RGPOT_CUH2_LIBRARY"
git -C "$S/src" rev-parse HEAD
run_case() { # name con budget
  local name=$1 con=$S/src/examples/fixtures/$2 budget=$3
  for arm in recommended plain; do
    local dir=$S/results/slab/$name/$arm
    mkdir -p "$dir"; cd "$dir"
    echo "$BIN/slab_adsorption $con $budget 1 $arm  (SEED_OFFSET=0..7)" >command.txt
    for seed in 0 1 2 3 4 5 6 7; do
      SEED_OFFSET=$seed timeout --signal=TERM --kill-after=30s 45m \
        "$BIN/slab_adsorption" "$con" "$budget" 1 "$arm" >seed_$seed.out 2>seed_$seed.err
      echo "$name $arm seed=$seed rc=$?"
    done
  done
  local dir=$S/results/slab/$name/random_relax
  mkdir -p "$dir"; cd "$dir"
  echo "$BIN/slab_random_relax $con $((budget * 8)) 0" >command.txt
  timeout --signal=TERM --kill-after=30s 90m "$BIN/slab_random_relax" "$con" "$((budget * 8))" 0 >seed_0.out 2>seed_0.err
  echo "$name random_relax rc=$?"
}
run_case cu100_h2 cuh2_fcc_slab.con 2500
run_case cu111_h6 cuh2_fcc_slab_h6.con 5000
echo SLAB_DONE
