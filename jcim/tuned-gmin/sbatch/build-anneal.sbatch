#!/bin/bash
#SBATCH -J jcim-build-anneal
#SBATCH -p cpu
#SBATCH -c 4
#SBATCH --mem=5500M
#SBATCH -t 02:00:00
#SBATCH -o $CAMPAIGN/slurm-logs/build-anneal-%j.out
# Same cargo invocation as scripts/gmin_panel/enter_tuned.sh, at the campaign commit.
set -euo pipefail
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
WORK=$C/work
SRC=$C/src
export PATH=$HOME/.cargo/bin:$PATH
cargo_home=${CARGO_HOME:-$HOME/.cargo}
cd "$SRC"
test -z "$(git status --porcelain)"
git rev-parse HEAD
CARGO_TARGET_DIR="$WORK/target" TMPDIR="$WORK/rustc-tmp" \
  RUSTFLAGS="--remap-path-prefix=${SRC}=/src --remap-path-prefix=${HOME}=/user --remap-path-prefix=${cargo_home}=/cargo" \
  cargo +1.88.0 build --release --locked \
    --example h2h_gmin_proof --example h2h_morse --example h2h_metal --example h2h_seed -j 4
for example in h2h_gmin_proof h2h_morse h2h_metal h2h_seed; do
  cp -a "$WORK/target/release/examples/$example" "$WORK/bin/"
done
sha256sum "$WORK"/bin/h2h_*
rustup run 1.88.0 rustc --version
