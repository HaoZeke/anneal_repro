#!/bin/sh
set -eu
# Build the three reference-minima binaries.
# Arguments: SW_ROOT TERSOFF_ROOT SC_ROOT OUT_DIR
# SW_ROOT must be ce0fce17813b71773a7121ead63435bac00f6ab8
# TERSOFF_ROOT must be 505f9fcb81993c74d5a9915bfe207198e04f901a
# SC_ROOT must be d9a1b24be6afd46ab4b904081ea77abb1d018bf3
SW=$1
TERS=$2
SC=$3
OUT=$4
FLAGS="-std=c++20 -O2 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror"
mkdir -p "$OUT"
compile() {
  g++ $FLAGS -I "$1/CppCore" -c "$2" -o "$3"
}
compile "$SW" "$SW/CppCore/rgpot/StillingerWeber/SWSi.cc" "$OUT/sw0.o"
compile "$SW" "$SW/CppCore/rgpot/nlist/HalfShell.cc" "$OUT/sw1.o"
compile "$SW" "$SW/CppCore/rgpot/nlist/HalfShellWalk.cc" "$OUT/sw2.o"
compile "$SW" "$SW/CppCore/rgpot/nlist/MinimumImage.cpp" "$OUT/sw3.o"
compile "$SW" "$SW/CppCore/rgpot/simd/exact_fma_hw.cc" "$OUT/sw4.o"
compile "$SW" "$SW/CppCore/rgpot/simd/exp.cc" "$OUT/sw5.o"
compile "$SW" "$(dirname "$0")/src/sw_minima.cc" "$OUT/sw6.o"
g++ $FLAGS "$OUT"/sw[0-6].o -o "$OUT/sw_minima"
compile "$TERS" "$TERS/CppCore/rgpot/Tersoff/TersoffSiC.cc" "$OUT/te0.o"
compile "$TERS" "$TERS/CppCore/rgpot/nlist/HalfShell.cc" "$OUT/te1.o"
compile "$TERS" "$TERS/CppCore/rgpot/nlist/HalfShellWalk.cc" "$OUT/te2.o"
compile "$TERS" "$TERS/CppCore/rgpot/nlist/MinimumImage.cpp" "$OUT/te3.o"
compile "$TERS" "$TERS/CppCore/rgpot/simd/exact_fma_hw.cc" "$OUT/te4.o"
compile "$TERS" "$TERS/CppCore/rgpot/simd/exp.cc" "$OUT/te5.o"
compile "$TERS" "$(dirname "$0")/src/tersoff_minima.cc" "$OUT/te6.o"
g++ $FLAGS "$OUT"/te[0-6].o -o "$OUT/tersoff_minima"
compile "$SC" "$SC/CppCore/rgpot/SuttonChen/SuttonChenPot.cc" "$OUT/sc0.o"
compile "$SC" "$SC/CppCore/rgpot/SuttonChen/SuttonChenScales.cc" "$OUT/sc1.o"
compile "$SC" "$SC/CppCore/rgpot/nlist/MinimumImage.cpp" "$OUT/sc2.o"
compile "$SC" "$SC/CppCore/rgpot/simd/exact_fma_hw.cc" "$OUT/sc3.o"
compile "$SC" "$SC/CppCore/rgpot/simd/exp.cc" "$OUT/sc4.o"
compile "$SC" "$(dirname "$0")/src/sc_minima.cc" "$OUT/sc5.o"
g++ $FLAGS "$OUT"/sc[0-5].o -o "$OUT/sc_minima"
