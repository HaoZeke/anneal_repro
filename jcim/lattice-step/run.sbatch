#!/bin/bash
#SBATCH -J lattice-step
#SBATCH -c 16
#SBATCH --mem=18G
#SBATCH -t 180
#SBATCH -o /path/to/campaign/lattice-step/slurm.out
set -euo pipefail
ROOT=/path/to/campaign
W=$ROOT/lattice-step
S=$W/src
cd "$W"
source "$HOME/.cargo/env" 2>/dev/null || true
if [ ! -d "$S" ]; then git -C "$ROOT/src" worktree add --detach "$S" 4e20e6b39bd5741df08974f1fcef6421b45bba07; fi
cd "$S"
git checkout -q -- src/methods/cluster_hopping.rs
python3 - <<'P'
import re
p='src/methods/cluster_hopping.rs'; t=open(p).read()
a="""    seen: &mut std::collections::HashSet<usize>,
) -> bool {
    !cfg.move_library.is_rigid_body()"""
assert t.count(a)==1
t=t.replace(a,"""    seen: &mut std::collections::HashSet<usize>,
) -> bool {
    std::env::var_os("ANNEAL_NO_BASIS_PROBE").is_none()
        && !cfg.move_library.is_rigid_body()""")
open(p,'w').write(t)
P
git diff --stat
export CARGO_TARGET_DIR=$W/target
cargo +1.88.0 build --release --locked --example h2h_gmin_proof --example h2h_morse --example h2h_metal --example h2h_seed -j 16 2>&1 | tail -3
BIN=$CARGO_TARGET_DIR/release/examples
sha256sum $BIN/h2h_gmin_proof $BIN/h2h_metal $BIN/h2h_morse $BIN/h2h_seed
mkdir -p "$W/out"
: > "$W/tasks.txt"
for arm in on off; do
  for seed in $(seq 2000 2011); do
    for s in lj38:400000:h2h_gmin_proof lj75:4000000:h2h_gmin_proof lj98:4000000:h2h_gmin_proof lj104:4000000:h2h_gmin_proof au38:400000:h2h_metal m80r6:4000000:h2h_morse m80r14:4000000:h2h_morse; do
      IFS=: read sys bud exe <<<"$s"
      echo "$arm $sys $seed $bud $exe" >> "$W/tasks.txt"
    done
  done
done
run_one() {
  arm=$1; sys=$2; seed=$3; bud=$4; exe=$5
  out="$W/out/${arm}_${sys}_${seed}.txt"
  [ -s "$out" ] && grep -q h2h_row "$out" && return 0
  if [ "$arm" = off ]; then export ANNEAL_NO_BASIS_PROBE=1; else unset ANNEAL_NO_BASIS_PROBE; fi
  cd "$S" && timeout 7200 env OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 H2H_BUDGET=$bud "$BIN/$exe" run "$sys" "$seed" > "$out" 2>&1 || echo "EXIT $?" >> "$out"
}
export -f run_one; export W S BIN
xargs -a "$W/tasks.txt" -P 16 -L 1 bash -c 'run_one "$@"' _
# library interface, probe off, LJ38 and LJ75
for seed in $(seq 2000 2011); do
  echo "lj 38 0 400000 $seed recommended -173.927427 $W/out/libnoprobe_lj38_$seed"
  echo "lj 75 0 4000000 $seed recommended -397.491331 $W/out/libnoprobe_lj75_$seed"
done > "$W/libtasks.txt"
cd "$S" && ANNEAL_NO_BASIS_PROBE=1 xargs -a "$W/libtasks.txt" -P 16 -L 1 sh -c '"$0" "$@" > "$8.stdout" 2>&1 || echo "EXIT $?" >> "$8.stdout"' "$BIN/h2h_seed"
echo ALLDONE
