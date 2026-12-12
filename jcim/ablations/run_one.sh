#!/usr/bin/env bash
# run_one.sh <system> <arm> <seed>; one knockout run on one core.
set -uo pipefail
CAMP=$HOME/ljwork/jcim-knockouts
sys=$1 arm=$2 seed=$3
out=$CAMP/results/raw/knockouts/${sys}_${arm}_${seed}.out
[[ -s $out ]] && grep -q "^${sys},anneal," "$out" && exit 0
unset H2H_KNOCKOUT H2H_NOSYM H2H_PAIR_SCALE H2H_BUDGET H2H_PRIORS H2H_BRANCH H2H_PLATEAU_HEAT H2H_CAP_TWIST H2H_BASIN_STRIDE
case $arm in
  recommended) ;;
  move_choice) export H2H_KNOCKOUT=move_choice ;;
  nosym) export H2H_NOSYM=1 ;;
  *) echo "bad arm $arm" >&2; exit 2 ;;
esac
case $sys in
  lj*) bin=$CAMP/bin/h2h_gmin_proof ;;
  m*) bin=$CAMP/bin/h2h_morse ;;
esac
export RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$CAMP/anneal"
"$bin" run "$sys" "$seed" >"$out.tmp" 2>"$out.err"
rc=$?
echo "exit=$rc" >>"$out.tmp"
mv "$out.tmp" "$out"
