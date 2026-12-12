#!/usr/bin/env bash
#SBATCH --job-name=jcim-ko-run
#SBATCH --partition=128cpu_256mem
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=256
#SBATCH --mem=200G
#SBATCH --time=03:15:00
#SBATCH --output=logs/run-%j.out
set -uo pipefail
CAMP=$HOME/ljwork/jcim-knockouts
cd "$CAMP"
echo "host=$(hostname) job=$SLURM_JOB_ID partition=$SLURM_JOB_PARTITION start=$(date -Is)"
lscpu | grep -E "Model name|^CPU\(s\)|Thread" || true
mkdir -p results/raw/knockouts results/raw/suites
export RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1
# Knockouts: longest systems first.
: >tasks.txt
for sys in lj104 lj98 m80r14 m80r6 lj75 lj55 lj38; do
  for arm in recommended move_choice nosym; do
    for seed in $(seq 2000 2011); do echo "$sys $arm $seed" >>tasks.txt; done
  done
done
( xargs -P 64 -L 1 bash "$CAMP/run_one.sh" <tasks.txt; echo "KNOCKOUTS_DONE $(date -Is)" ) &
(
  cd "$CAMP/anneal"
  S=$CAMP/results/raw/suites
  python3 scripts/run_info_rl_suites.py --binary "$CAMP/bin/h2h_seed" \
    --suite-b-out "$S/suite_b.csv" --suite-b-seeds 12 --workers 48 >"$S/suite_b.log" 2>&1
  echo "SUITE_B rc=$? $(date -Is)"
  for sysname in LJ38 LJ55 TIP4P_8 TIP4P_12; do
    python3 scripts/run_info_rl_suites.py --binary "$CAMP/bin/h2h_seed" \
      --systems "$sysname" --suite-a-out "$S/suite_a_$sysname.csv" --workers 60 >"$S/suite_a_$sysname.log" 2>&1
    echo "SUITE_A $sysname rc=$? $(date -Is)"
  done
) &
wait
echo "ALL_DONE $(date -Is)"
