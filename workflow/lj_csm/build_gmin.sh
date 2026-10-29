#!/bin/bash
# Build the 2014 OptBench GMIN, wales-27058.tar.bz2, which is the source
# the LJ75 audit measured. The later Wales svn tree, compiled with
# gfortran 14.3 and OpenBLAS, is a different search: LJ75 PAR-2 80459.495
# against the audit 58029.630. This script uses Ubuntu gfortran 13.3.0
# and the tarball's own BLAS, which is the build that matches the audit
# call on every start.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
tarball=${GMIN_TARBALL:-$root/results/cache/wales-27058.tar.bz2}
expected=144a703eef674a826191308b9f8dfda548d88fc7a50323687e7cc1f6e64bf348
if [ ! -f "$tarball" ]; then
  mkdir -p "$(dirname "$tarball")"
  curl -fL --retry 3 -o "$tarball" https://optbench.org/codes/wales-27058.tar.bz2
fi
got=$(sha256sum "$tarball" | awk '{print $1}')
if [ "$got" != "$expected" ]; then
  echo "optbench tarball sha256 $got" >&2
  exit 2
fi
src="<tmp>/gmin-27058/wales/GMIN/source"
binary="<tmp>/gmin-27058/wales/GMIN/bin/GMIN"
if [ ! -x "$binary" ]; then
  rm -rf "<tmp>/gmin-27058"
  mkdir -p "<tmp>/gmin-27058"
  tar -xjf "$tarball" -C "<tmp>/gmin-27058"
  python3 - "$src" << 'PY'
from pathlib import Path
import sys
src = Path(sys.argv[1])
fortran = src / "biased_torsional_sampling.f90"
text = fortran.read_text()
repls = {
    "C(3*(a3-1)+1:3*(a3-1)+1)": "C(3*(a3-1)+1:3*(a3-1)+3)",
    "C(3*(a2-1)+1:3*(a2-1)+1)": "C(3*(a2-1)+1:3*(a2-1)+3)",
    "C(3*(a4-1)+1:3*(a4-1)+1)": "C(3*(a4-1)+1:3*(a4-1)+3)",
}
for old, new in repls.items():
    if old not in text and new not in text:
        raise SystemExit(f"missing slice {old}")
    text = text.replace(old, new)
fortran.write_text(text)
makefile = src / "Makefile"
block = """
# LJ75 audit: Ubuntu gfortran 13.3.0, -O2, the tarball's BLAS.
FC = gfortran-13
FFLAGS = -ffixed-line-length-132 -O2 -ffree-line-length-0
NOOPT = -O0 -ffixed-line-length-132
SWITCH = gfortran
SEARCH_PATH = -I. -I./amber12_dummies
LIBS = libmyblas.a libmylapack.a libmyblas.a
LDFLAGS = -L.
FREEFORMAT_FLAG = -ffree-form
EXTRA_FLAGS = -I
MOD_LOCATION = -J $(@D)
"""
makefile.write_text(makefile.read_text() + block)
PY
  if ! command -v gfortran-13 >/dev/null 2>&1; then
    echo "gfortran-13 is required: GNU Fortran (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0" >&2
    exit 2
  fi
  if [ ! -x /lib/cpp ]; then
    echo "/lib/cpp is required to preprocess GMIN" >&2
    exit 2
  fi
  echo "gfortran=$(gfortran-13 --version | awk 'NR==1{print}')"
  (
    cd "$src"
    export PWD="$src"
    make -j1
  )
fi
mkdir -p "$(dirname "$output")"
cp "$binary" "$output"
chmod +x "$output"
