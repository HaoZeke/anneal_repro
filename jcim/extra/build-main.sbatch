#!/bin/bash
#SBATCH -J jr-build
#SBATCH -p cpu
#SBATCH -c 4
#SBATCH --mem=5500M
#SBATCH -t 02:00:00
#SBATCH -o /path/to/campaign/logs/build-main-%j.out
# Unpatched drivers at the pinned commit, then the same tree with
# patches/evidence-dump.patch applied (examples only; the library is untouched).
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
echo "cargo=$(rustup run 1.88.0 cargo --version)"
mkdir -p "$S/work/target" "$S/work/rustc-tmp" "$S/bin/unpatched" "$S/bin/patched"
export CARGO_TARGET_DIR="$S/work/target" TMPDIR="$S/work/rustc-tmp"
export RUSTFLAGS="--remap-path-prefix=${SRC}=/src --remap-path-prefix=${HOME}=/user --remap-path-prefix=${cargo_home}=/cargo"
EX="h2h_gmin_proof h2h_morse h2h_metal h2h_seed landfold_campaign"
args=(); for e in $EX; do args+=(--example "$e"); done
cargo +1.88.0 build --release --locked "${args[@]}" -j 4
for e in $EX; do cp -a "$CARGO_TARGET_DIR/release/examples/$e" "$S/bin/unpatched/"; done
git apply -p1 "$S/patches/evidence-dump.patch"
git status --porcelain
cargo +1.88.0 build --release --locked --example h2h_gmin_proof --example h2h_morse -j 4
for e in h2h_gmin_proof h2h_morse; do cp -a "$CARGO_TARGET_DIR/release/examples/$e" "$S/bin/patched/"; done
sha256sum "$S"/bin/unpatched/* "$S"/bin/patched/* | tee "$S/bin/SHA256SUMS"
ldd "$S/bin/unpatched/h2h_gmin_proof"
echo BUILD_OK
