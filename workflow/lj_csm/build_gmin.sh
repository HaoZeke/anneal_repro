#!/bin/bash
# Build the 2014 OptBench GMIN the LJ boards are compared with.
# gfortran 13 rejects two length-1 slices assigned to length-3 vectors in
# biased_torsional_sampling.f90. Those end indices become +3. The routine is
# not on the Lennard-Jones path. The makefile block is switched to gfortran -O2.
set -euo pipefail
output=$1
root=$(cd "$(dirname "$0")/../.." && pwd)
tarball=${GMIN_TARBALL:-/tmp/wales-27058.tar.bz2}
expected=144a703eef674a826191308b9f8dfda548d88fc7a50323687e7cc1f6e64bf348
if [ ! -f "$tarball" ]; then
  curl -fL --retry 3 -o "$tarball" https://optbench.org/codes/wales-27058.tar.bz2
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
makefile = src / "Makefile"
make = makefile.read_text()
old = """ FFLAGS= -132 -O3
# FFLAGS= -132 -Vaxlib -O3 # for ifc
# FFLAGS= -132 -O3 -ip -static # -ipo or -fast doesnt work 
# FFLAGS= -132 -O4
## FFLAGS= -O2 -extend_source -g -traceback
 NOOPT= -132 -O0
 SWITCH=ifort
 SEARCH_PATH= -I. -I./amber12_dummies
# SEARCH_PATH= -I..
 LDFLAGS= -L.
 LIBS = libmyblas.a libmylapack.a libmyblas.a  
 FREEFORMAT_FLAG= -free
 EXTRA_FLAGS=-I
 MOD_LOCATION= -module $(@D)
"""
new = """FC = gfortran
FFLAGS= -ffixed-line-length-132 -O2 -ffree-line-length-0
NOOPT= -O0 -ffixed-line-length-132
SWITCH=gfortran
SEARCH_PATH= -I. -I./amber12_dummies
LDFLAGS= -L.
LIBS = libmylapack.a libmyblas.a
FREEFORMAT_FLAG= -ffree-form
EXTRA_FLAGS=-I
MOD_LOCATION= -J$(@D)
"""
if old in make:
    make = make.replace(old, new, 1)
elif "FC = gfortran" not in make:
    raise SystemExit("makefile compiler block not found")
makefile.write_text(make)
PY
  # GNU make keeps the caller's PWD, and this makefile turns that into
  # include paths. Build from the source directory so PWD is that directory.
  (
    cd "$src"
    export PWD="$src"
    make -j1
  )
fi
mkdir -p "$(dirname "$output")"
cp "$binary" "$output"
chmod +x "$output"
