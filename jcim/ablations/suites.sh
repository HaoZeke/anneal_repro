#!/usr/bin/env bash
# Suites B then A inside the run allocation; python3.12 because the compute image has 3.6.
set -uo pipefail
CAMP=$HOME/ljwork/jcim-knockouts
PY=$HOME/.local/bin/python3.12
export RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1
unset H2H_KNOCKOUT H2H_NOSYM
cd "$CAMP/anneal"
S=$CAMP/results/raw/suites
echo "host=$(hostname) py=$($PY --version) start=$(date -Is)"
$PY scripts/run_info_rl_suites.py --binary "$CAMP/bin/h2h_seed" \
  --suite-b-out "$S/suite_b.csv" --suite-b-seeds 12 --workers 48 >"$S/suite_b.log" 2>&1
echo "SUITE_B rc=$? $(date -Is)"
for sysname in LJ38 LJ55 TIP4P_8 TIP4P_12; do
  $PY scripts/run_info_rl_suites.py --binary "$CAMP/bin/h2h_seed" \
    --systems "$sysname" --suite-a-out "$S/suite_a_$sysname.csv" --workers 60 >"$S/suite_a_$sysname.log" 2>&1
  echo "SUITE_A $sysname rc=$? $(date -Is)"
done
echo "SUITES_DONE $(date -Is)"
