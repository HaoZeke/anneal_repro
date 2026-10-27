#!/bin/bash
# Build GMIN from the checked Wales svn tarball (not the OptBench tarball).
# gfortran rejects two length-1 slices assigned to length-3 vectors in
# biased_torsional_sampling.f90. Those end indices become +3. The routine is
# not on the Lennard-Jones path. gmin-gfortran.patch is the makefile that
# links this tarball with gfortran -O2. libmyblas.a has no complex LAPACK,
# so the link adds the system OpenBLAS. The audit compiler is gfortran 13.3.0.
# This script uses the Pixi lock's conda-forge gfortran 14.3.0 when GFORTRAN
# is unset. A PAR-2 difference against 58029.630 is a bug, not a compiler excuse.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
tarball=${GMIN_TARBALL:-$root/results/cache/wales-svn.tar.bz2}
expected=e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd
if [ ! -f "$tarball" ]; then
  mkdir -p "$(dirname "$tarball")"
  curl -fL --retry 3 -o "$tarball" https://www-wales.ch.cam.ac.uk/svn.tar.bz2
fi
got=$(sha256sum "$tarball" | awk '{print $1}')
if [ "$got" != "$expected" ]; then
  echo "wales tarball sha256 $got" >&2
  exit 2
fi
src=/tmp/gmin-2014/wales/GMIN/source
binary=/tmp/gmin-2014/wales/GMIN/bin/GMIN
if [ ! -x "$binary" ]; then
  if [ ! -f "$src/Makefile" ]; then
    mkdir -p /tmp/gmin-2014
    tar -xjf "$tarball" -C /tmp/gmin-2014
  fi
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
PY
  patch --forward --batch -d "$src" -p1 < "$root/workflow/lj_csm/gmin-gfortran.patch"
  if [ ! -x "$src/porfuncs.sh" ]; then
    cp "$src/../../INTERFACES/porfuncs.sh" "$src/porfuncs.sh"
    chmod +x "$src/porfuncs.sh"
  fi
  if [ -z "${GFORTRAN:-}" ]; then
    if ! command -v pixi >/dev/null 2>&1; then
      echo "pixi is required to select conda-forge gfortran 14.3.0" >&2
      exit 2
    fi
    GFORTRAN=$(pixi exec --spec gfortran=14.3.0 -- bash -c 'command -v gfortran')
  fi
  openblas=$(find /usr/lib /usr/lib/x86_64-linux-gnu -name 'libopenblas.so' -print -quit)
  if [ -z "$openblas" ]; then
    echo "OpenBLAS supplies zheev/zgemm/zaxpy/zgesv/zdscal; libmyblas.a does not" >&2
    exit 2
  fi
  export OPENBLAS="-L$(dirname "$openblas") -lopenblas"
  echo "gfortran=$("$GFORTRAN" --version | awk 'NR==1{print}')"
  echo "scored_gfortran=GNU Fortran (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
  echo "openblas=$openblas"
  mkdir -p "$(dirname "$binary")"
  # GNU make keeps the caller's PWD, and this makefile turns that into
  # include paths. Build from the source directory so PWD is that directory.
  (
    cd "$src"
    export PWD="$src"
    export PATH="$(dirname "$GFORTRAN"):$PATH"
    make -j1
  )
fi
mkdir -p "$(dirname "$output")"
cp "$binary" "$output"
chmod +x "$output"
