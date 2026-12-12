#!/bin/bash
#SBATCH -J jr-build-v2
#SBATCH -p cpu
#SBATCH -c 2
#SBATCH --mem=3000M
#SBATCH -t 00:30:00
#SBATCH -o /path/to/campaign/logs/build-patch-v2-%j.out
# Rebuild the two patched drivers with patches/evidence-dump-v2.patch. Same
# tree, target directory and flags as build-main.sbatch; the library is not rebuilt.
set -euo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
SRC=$S/build-src
export PATH=$HOME/.cargo/bin:$PATH
cargo_home=${CARGO_HOME:-$HOME/.cargo}
cd "$SRC"
git checkout -q -- examples/h2h_gmin_proof.rs examples/h2h_morse.rs
test -z "$(git status --porcelain)"
echo "commit=$(git rev-parse HEAD)"
echo "rustc=$(rustup run 1.88.0 rustc --version)"
git apply -p1 "$S/patches/evidence-dump-v2.patch"
git status --porcelain
export CARGO_TARGET_DIR="$S/work/target" TMPDIR="$S/work/rustc-tmp"
export RUSTFLAGS="--remap-path-prefix=${SRC}=/src --remap-path-prefix=${HOME}=/user --remap-path-prefix=${cargo_home}=/cargo"
cargo +1.88.0 build --release --locked --example h2h_gmin_proof --example h2h_morse -j 2
mkdir -p "$S/bin/patched-v1"
mv "$S"/bin/patched/h2h_gmin_proof "$S"/bin/patched/h2h_morse "$S/bin/patched-v1/"
for e in h2h_gmin_proof h2h_morse; do cp -a "$CARGO_TARGET_DIR/release/examples/$e" "$S/bin/patched/"; done
sha256sum "$S"/bin/unpatched/* "$S"/bin/patched/* "$S"/bin/patched-v1/* | tee "$S/bin/SHA256SUMS"
echo BUILD_V2_OK
