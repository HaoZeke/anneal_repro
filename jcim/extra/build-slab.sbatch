#!/bin/bash
#SBATCH -J jr-build-slab
#SBATCH -p cpu
#SBATCH -c 4
#SBATCH --mem=5500M
#SBATCH -t 01:30:00
#SBATCH -o /path/to/campaign/logs/build-slab-%j.out
# CuH2 engine from rgpot 25c759da through scripts/build_librgpot_cuh2.sh, then
# the two slab examples with the feature set of scripts/run_cuh2_fcc_rec.sh.
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
SRC=$S/src
export PATH=$HOME/.cargo/bin:$PATH
cargo_home=${CARGO_HOME:-$HOME/.cargo}
mkdir -p "$S/work/target-slab" "$S/work/rustc-tmp" "$S/work/tmp" "$S/engines" "$S/bin/slab"
cd "$SRC"
test -z "$(git status --porcelain)" || { echo "src is dirty"; exit 1; }
echo "commit=$(git rev-parse HEAD)"
echo "rustc=$(rustup run 1.88.0 rustc --version)"
echo "rgpot=$(git -C "$S/rgpot" rev-parse HEAD)"
TMPDIR=$S/work/tmp bash scripts/build_librgpot_cuh2.sh "$S/rgpot" "$S/engines/librgpot_cuh2.so"
echo "engine_rc=$?"
export CARGO_TARGET_DIR="$S/work/target-slab" TMPDIR="$S/work/rustc-tmp"
export RUSTFLAGS="--remap-path-prefix=${SRC}=/src --remap-path-prefix=${HOME}=/user --remap-path-prefix=${cargo_home}=/cargo"
cargo +1.88.0 build --locked --release --features rgpot-ex,featomic,bank-rpc \
  --example slab_adsorption --example slab_random_relax -j 4
echo "cargo_rc=$?"
for e in slab_adsorption slab_random_relax; do cp -a "$CARGO_TARGET_DIR/release/examples/$e" "$S/bin/slab/"; done
sha256sum "$S"/bin/slab/* "$S"/engines/librgpot_cuh2.so | tee "$S/bin/SHA256SUMS.slab"
git status --porcelain
echo BUILD_SLAB_DONE
