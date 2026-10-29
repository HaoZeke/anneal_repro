#!/bin/bash
# water_hexamer at 66f64a69, linked to the existing water-env libraries.
# water-within-budget.patch charges an external polish against the campaign
# budget when WATER_POLISH_WITHIN_BUDGET=1. Unset, the driver is 66f64a69.
# This does not rebuild crest or tblite and does not replace water_hexamer.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
stamp=$(cat "$root/workflow/lj_hit_scoring/66f64a69.patch" "$root/workflow/lj_hit_scoring/water-within-budget.patch" | sha256sum | awk '{print $1}')
if [ -f "$output" ] && [ -f "${output}.stamp" ] && [ "$(cat "${output}.stamp")" = "$stamp" ]; then
  exit 0
fi
dest=$(cd "$root/results/water-env" && pwd)
if [ ! -x "$dest/bin/crest" ] || [ ! -f "$dest/lib/libira.so" ]; then
  echo "water-env is missing; build_water_env has to run first" >&2
  exit 2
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
if [ -z "${GFORTRAN:-}" ]; then
  if ! command -v pixi >/dev/null 2>&1; then
    echo "pixi is required to select conda-forge gfortran 14.3.0" >&2
    exit 2
  fi
  GFORTRAN=$(pixi exec --spec gfortran=14.3.0 -- bash -c 'command -v gfortran')
fi
export PATH="$(dirname "$cargo_bin"):/usr/bin:${PATH:-}"
export CC=/usr/bin/gcc
gfortran_lib=$(cd "$(dirname "$GFORTRAN")/../lib" && pwd)
export LIBRARY_PATH="/usr/lib/x86_64-linux-gnu:${gfortran_lib}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-<tmp>/water-66-target}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export IRA_LIB_DIR="$dest/lib"
build=${WATER_66_SRC:-"<tmp>/water-66-rule-src"}
rm -rf "$build"
mkdir -p "$build"
tar -C "$root/anneal" --exclude target --exclude .git -cf - . | tar -C "$build" -xf -
patch -p1 -d "$build" < "$root/workflow/lj_hit_scoring/66f64a69.patch"
patch -p1 -d "$build" < "$root/workflow/lj_hit_scoring/water-within-budget.patch"
(
  cd "$build"
  cargo build --release --offline --locked --example water_hexamer --features rgpot-ex,featomic,bank-rpc,ira
)
mkdir -p "$(dirname "$output")"
cp "$CARGO_TARGET_DIR/release/examples/water_hexamer" "$output"
chmod +x "$output"
rustc --version > "${output}.rustc"
sha256sum "$output" | awk '{print $1}' > "${output}.sha256"
printf '%s\n' "$stamp" > "${output}.stamp"
