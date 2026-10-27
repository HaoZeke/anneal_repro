#!/bin/bash
# Build lj_trace and ljrunner from the vendored anneal pin plus the
# trace-entropy patch. The vendored tree is copied. The pin itself is not
# edited, so lj_board keeps building the unpatched snapshot.
set -euo pipefail
trace_out=$1
runner_out=$2
root=$(cd "$(dirname "$0")/../.." && pwd)
commit=$(awk -F= '/^[[:space:]]*commit =/{gsub(/ /,"",$2); print $2}' "$root/anneal/.gitrepo")
if [ -z "$commit" ]; then
  echo "anneal/.gitrepo has no commit pin" >&2
  exit 2
fi
patch=$root/workflow/anneal_trace/trace-entropy.patch
echo "anneal pin $commit" >&2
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
cache=$root/results/cache
build=$cache/anneal-trace-src
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$cache/anneal-trace-target}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-4}"
unset RUSTFLAGS || true
token="$commit $(sha256sum "$patch" | awk '{print $1}')"
stamp=$cache/anneal-trace-src.stamp
if [ ! -f "$stamp" ] || [ "$(cat "$stamp")" != "$token" ] || [ ! -f "$build/examples/lj_trace.rs" ]; then
  rm -rf "$build"
  mkdir -p "$cache"
  python3 - "$root" "$build" << 'PY'
import shutil, sys
from pathlib import Path
root, build = map(Path, sys.argv[1:])
shutil.copytree(root / "anneal", build, symlinks=True, ignore=shutil.ignore_patterns("target", ".pixi"))
PY
  # patch(1) applies against the working directory. git apply walks up to
  # the port repository and skips every hunk, then returns success.
  (cd "$build" && patch -p1 --forward --batch < "$patch")
  for needed in examples/lj_trace.rs examples/ljrunner.rs src/search_trace.rs; do
    if [ ! -f "$build/$needed" ]; then
      echo "trace patch did not create $needed" >&2
      exit 2
    fi
  done
  printf '%s\n' "$token" > "$stamp"
fi
(
  cd "$build"
  cargo build --release --locked --example lj_trace --example ljrunner
)
mkdir -p "$(dirname "$trace_out")" "$(dirname "$runner_out")"
cp "$CARGO_TARGET_DIR/release/examples/lj_trace" "$trace_out"
cp "$CARGO_TARGET_DIR/release/examples/ljrunner" "$runner_out"
chmod +x "$trace_out" "$runner_out"
