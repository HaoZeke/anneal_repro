#!/bin/bash
# paper_controls at 66f64a69, plus a one-seed filter so a cell can run one
# seed. The filter does not change that seed's search. The audited pin
# stays 36086e98; lj_cell still builds lj_board from anneal/.gitrepo.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
stamp=$(cat "$root/workflow/lj_hit_scoring/66f64a69.patch" "$root/workflow/lj_hit_scoring/paper-one-seed.patch" | sha256sum | awk '{print $1}')
if [ -f "$output" ] && [ -f "${output}.stamp" ] && [ "$(cat "${output}.stamp")" = "$stamp" ]; then
  exit 0
fi
cargo_bin=""
for candidate in /usr/local/rustup/toolchains/*/bin/cargo "${CARGO_HOME:-/usr/local/cargo}/bin/cargo" "$(command -v cargo || true)"; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then
    version=$("$candidate" --version | awk '{print $2}')
    major=${version%%.*}
    rest=${version#*.}
    minor=${rest%%.*}
    if [ "$major" -gt 1 ] || { [ "$major" -eq 1 ] && [ "$minor" -ge 88 ]; }; then
      cargo_bin=$candidate
      break
    fi
  fi
done
if [ -z "$cargo_bin" ]; then
  echo "cargo 1.88 or newer is required" >&2
  exit 2
fi
export PATH="$(dirname "$cargo_bin"):${PATH:-}"
export RUSTUP_HOME="${RUSTUP_HOME:-/usr/local/rustup}"
export CARGO_HOME="${CARGO_HOME:-/usr/local/cargo}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-<tmp>/lj-hit-scoring-target}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-4}"
build=${LJ_HIT_SRC:-"<tmp>/lj-hit-scoring-src"}
rm -rf "$build"
mkdir -p "$build"
tar -C "$root/anneal" --exclude target --exclude .git -cf - . | tar -C "$build" -xf -
patch -p1 -d "$build" < "$root/workflow/lj_hit_scoring/66f64a69.patch"
patch -p1 -d "$build" < "$root/workflow/lj_hit_scoring/paper-one-seed.patch"
(
  cd "$build"
  cargo build --release --offline --locked --example paper_controls
)
mkdir -p "$(dirname "$output")"
cp "$CARGO_TARGET_DIR/release/examples/paper_controls" "$output"
chmod +x "$output"
rustc --version > "${output}.rustc"
sha256sum "$output" | awk '{print $1}' > "${output}.sha256"
printf '%s\n' "$stamp" > "${output}.stamp"
