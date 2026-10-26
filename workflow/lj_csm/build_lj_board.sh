#!/bin/bash
# Build lj_board against the vendored anneal snapshot. The binary is not
# part of the library; the snapshot tree is copied and the harness is added
# only in that copy.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
commit=$(awk -F= '/^[[:space:]]*commit =/{gsub(/ /,"",$2); print $2}' "$root/anneal/.gitrepo")
if [ "$commit" != "da7f942298a666843fa61118fef786a0e2b73b4c" ]; then
  echo "anneal snapshot is $commit" >&2
  exit 2
fi
export PATH="/usr/local/cargo/bin:${PATH:-}"
export RUSTUP_HOME="${RUSTUP_HOME:-/usr/local/rustup}"
export CARGO_HOME="${CARGO_HOME:-/usr/local/cargo}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-/tmp/lj-csm-target}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-4}"
build=/tmp/lj-csm-build/anneal
if [ ! -f "$build/examples/lj_board.rs" ] || ! cmp -s "$root/workflow/lj_csm/lj_board.rs" "$build/examples/lj_board.rs"; then
  rm -rf /tmp/lj-csm-build
  mkdir -p /tmp/lj-csm-build
  python3 - "$root" "$build" << 'PY'
import shutil, sys
from pathlib import Path
root, build = map(Path, sys.argv[1:])
shutil.copytree(root / "anneal", build, symlinks=True, ignore=shutil.ignore_patterns("target", ".pixi"))
(build / "examples").mkdir(exist_ok=True)
shutil.copy(root / "workflow/lj_csm/lj_board.rs", build / "examples/lj_board.rs")
cargo = (build / "Cargo.toml").read_text()
needle = 'name = "lj_board"\npath = "examples/lj_board.rs"\n'
if needle not in cargo:
    cargo += '\n[[bin]]\nname = "lj_board"\npath = "examples/lj_board.rs"\n'
    (build / "Cargo.toml").write_text(cargo)
PY
fi
(
  cd "$build"
  cargo build --release --locked --bin lj_board
)
mkdir -p "$(dirname "$output")"
cp "$CARGO_TARGET_DIR/release/lj_board" "$output"
chmod +x "$output"
