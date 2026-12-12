#!/bin/bash
#SBATCH -J jr-slab
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=600M
#SBATCH -t 01:30:00
#SBATCH -o /path/to/campaign/logs/run-slab-arm-%j.out
# run-slab-arm.sbatch <case> <con fixture> <budget> <recommended|plain|random_relax>
# One arm of run-slab.sbatch, so the arms can run side by side. Same commands.
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
BIN=$S/bin/slab
name=$1 con=$S/src/examples/fixtures/$2 budget=$3 arm=$4
export RGPOT_CUH2_LIBRARY=$S/engines/librgpot_cuh2.so
export POTENTIAL_LIBRARY=$RGPOT_CUH2_LIBRARY
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
unset TWO_PHASE_KAPPA TWO_PHASE_MU TWO_PHASE_BETA TARGET_ENERGY ANNEAL_SLAB_ARM ANNEAL_SOAP_MODE HISTORY_REPLICAS BANK_RPC BANK_SHARING
sha256sum "$BIN"/* "$RGPOT_CUH2_LIBRARY"
git -C "$S/src" rev-parse HEAD
dir=$S/results/slab/$name/$arm
mkdir -p "$dir"; cd "$dir"
if [[ $arm == random_relax ]]; then
  echo "$BIN/slab_random_relax $con $((budget * 8)) 0" >command.txt
  timeout --signal=TERM --kill-after=30s 80m "$BIN/slab_random_relax" "$con" "$((budget * 8))" 0 >seed_0.out 2>seed_0.err
  echo "$name random_relax rc=$?"
else
  echo "$BIN/slab_adsorption $con $budget 1 $arm  (SEED_OFFSET=0..7)" >command.txt
  for seed in 0 1 2 3 4 5 6 7; do
    if grep -q "^  wrote best_slab" seed_$seed.out 2>/dev/null; then echo "keep $name $arm seed=$seed"; continue; fi
    start=$(date +%s)
    SEED_OFFSET=$seed timeout --signal=TERM --kill-after=30s 45m \
      "$BIN/slab_adsorption" "$con" "$budget" 1 "$arm" >seed_$seed.out 2>seed_$seed.err
    echo "$name $arm seed=$seed rc=$? wall_s=$(( $(date +%s) - start ))"
  done
fi
echo SLAB_ARM_DONE
