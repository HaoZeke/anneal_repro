#!/bin/bash
# Build the water stack the h2h-water-v7 handoff describes.
# The scored crest stub is the small dynamically linked meson executable
# (libcrest.so holds the code). The scored libtblite is a source build of
# tblite fa8a4416, not the conda-forge shared library.
# This image has no gfortran 13.3.0 and no rustc 1.99.1, and the scored
# water.xyz bytes are not in the handoff. The script says so in
# ENVIRONMENT.txt and does not call the result verified-from-handoff.
set -euo pipefail
mkdir -p "$1"
dest=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
cache=${WATER_CACHE:-$root/results/cache/water}
mkdir -p "$cache" "$dest/bin" "$dest/lib" "$dest/include"

tblite_commit=fa8a4416e8fe093d0075bc10ac875494c2a449a9
crest_commit=af7eb9927e2b36e24b14055f9eba3bea5be0014e
anneal_commit=36086e988c5a71c156ffcbde152bf321a6f5ef25
ira_base=4bb1319042d22181a7d86e342f809c055122865f
ira_commit=82f278c6cdf8abfafc7d2db85266207661ddaaa1
patch=$root/workflow/molecular/crest-tblite-link.patch
format_patch=$root/workflow/molecular/crest-ancopt-format.patch
ira_patch=$root/workflow/molecular/ira-82f278c6.patch
engine_src=$root/workflow/molecular/rgpot_tblite.c
patch_sha=e7db353dc479b43f36b6ee7cbeee0f3049c49c72e28b7cbb3f30198cee7dbc07
format_sha=38b9c91d643c6b5336b91bbcfe374c6cfa35d0535fa280951e7e49e60cfabc71
engine_sha=f354ce8aa2f1e6babda5f7c28eafa600b7ece4aecd4b75d6d444e02a1a7aaa82
got=$(sha256sum "$patch" | awk '{print $1}')
if [ "$got" != "$patch_sha" ]; then
  echo "crest patch sha256 $got" >&2
  exit 2
fi
got=$(sha256sum "$format_patch" | awk '{print $1}')
if [ "$got" != "$format_sha" ]; then
  echo "crest format patch sha256 $got" >&2
  exit 2
fi
got=$(sha256sum "$engine_src" | awk '{print $1}')
if [ "$got" != "$engine_sha" ]; then
  echo "rgpot_tblite.c sha256 $got" >&2
  exit 2
fi

if [ -z "${GFORTRAN:-}" ]; then
  if ! command -v pixi >/dev/null 2>&1; then
    echo "pixi is required to select conda-forge gfortran 14.3.0" >&2
    exit 2
  fi
  GFORTRAN=$(pixi exec --spec gfortran=14.3.0 -- bash -c 'command -v gfortran')
fi
# conda-forge's bin directory ships its own ld. That ld does not search
# /usr/lib/x86_64-linux-gnu, so a later cargo link of libira fails.
# Fortran compiles use the absolute FC. Only the IRA make, whose
# makefile names `gfortran` on PATH, sees that directory.
export FC=$GFORTRAN
export CC=/usr/bin/gcc
export CXX=/usr/bin/g++
openblas=/usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblasp-r0.3.26.so
if [ ! -f "$openblas" ]; then
  echo "missing Ubuntu OpenBLAS 0.3.26 at $openblas" >&2
  exit 2
fi

fetch() {
  url=$1
  commit=$2
  dir=$3
  if [ ! -d "$dir/.git" ]; then
    git init -q "$dir"
    git -C "$dir" remote add origin "$url"
  fi
  if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$commit" ]; then
    git -C "$dir" fetch --depth 1 origin "$commit"
    git -C "$dir" checkout -q --force FETCH_HEAD
  fi
}

fetch https://github.com/tblite/tblite "$tblite_commit" "$cache/tblite"
fetch https://github.com/crest-lab/crest "$crest_commit" "$cache/crest"
fetch https://github.com/mammasmias/IterativeRotationsAssignments "$ira_base" "$cache/ira"
if git -C "$cache/ira" apply --check "$ira_patch" 2>/dev/null; then
  git -C "$cache/ira" apply "$ira_patch"
fi
# The workspace anneal tree is the audited 36086e98 pin. It does not read
# WATER_START_XYZ and it has no external answer polish. The patch adds the
# absolute start file and the opt-in 876a2d92 polish. Unset, the search is
# the 36086e98 search from that file.
water_patch=$root/workflow/molecular/water-36086.patch
anneal_src=$cache/anneal-36086
water_patch_sha=$(sha256sum "$water_patch" | awk '{print $1}')
if [ "$(cat "$anneal_src/.water-patch-sha" 2>/dev/null || true)" != "$water_patch_sha" ]; then
  rm -rf "$anneal_src"
  mkdir -p "$anneal_src"
  tar -C "$root/anneal" --exclude target --exclude .git -cf - . | tar -C "$anneal_src" -xf -
  patch -p1 -d "$anneal_src" < "$water_patch"
  echo "$water_patch_sha" > "$anneal_src/.water-patch-sha"
fi
if ! grep -q "Reserve equal to the budget leaves no search" "$anneal_src/examples/water_hexamer.rs"; then
  patch -p1 -d "$anneal_src" < "$root/workflow/molecular/water-crest-fair.patch"
fi

tblite_so=$(find "$dest" -name libtblite.so.0.7.0 -print -quit || true)
if [ -z "$tblite_so" ]; then
  if [ -d "$cache/tblite/build" ]; then
    meson setup "$cache/tblite/build" "$cache/tblite" --wipe --reconfigure \
      --prefix="$dest" --buildtype=debugoptimized \
      -Ddefault_library=shared -Dlapack=openblas -Dopenmp=true \
      -Dapi=true -Dpython=false -Dddx=false -Dhdf5=disabled -Dtrexio=disabled
  else
    meson setup "$cache/tblite/build" "$cache/tblite" \
      --prefix="$dest" --buildtype=debugoptimized \
      -Ddefault_library=shared -Dlapack=openblas -Dopenmp=true \
      -Dapi=true -Dpython=false -Dddx=false -Dhdf5=disabled -Dtrexio=disabled
  fi
  ninja -j "${WATER_BUILD_JOBS:-2}" -C "$cache/tblite/build"
  ninja -j "${WATER_BUILD_JOBS:-2}" -C "$cache/tblite/build" install
fi
# The installed tblite.pc names tblite's modules and not the mctc-lib
# modules crest's tblite_api uses. Those .mod files stay in the tblite
# build tree. Copy them next to the installed tblite modules.
moddir=$(find "$dest/include" -type d -name 'gcc-*' -print -quit)
if [ -z "$moddir" ]; then
  echo "tblite installed no gcc module directory" >&2
  exit 2
fi
# Only mctc-lib. Copying tblite's toml-f modules ahead of CREST's own
# toml-f makes gfortran reject the lexer type.
find "$moddir" -name '*.mod' ! -name 'tblite_*' -delete
find "$cache/tblite/build/subprojects/mctc-lib" -name '*.mod' -exec cp -f {} "$moddir/" \;

# CREST CI at af7eb992 tests GNU Fortran 11 and 12, plus Intel oneAPI
# 2023.1.0. It does not test 13 or 14. The ancopt and rfo progress lines
# omit commas that those CI compilers accept and that gfortran 14 rejects
# at run time. The format patch inserts the commas. A gfortran 13 rebuild
# would not match that CI matrix and would keep the nonstandard format.
format_applied=0
if git -C "$cache/crest" apply --reverse --check --include='src/*' "$format_patch" >/dev/null 2>&1; then
  format_applied=1
fi
if [ ! -x "$cache/crest/build/crest" ]; then
  git -C "$cache/crest" checkout -q --force "$crest_commit"
  git -C "$cache/crest" apply --include='src/*' "$patch"
  git -C "$cache/crest" apply --include='src/*' "$format_patch"
  # CREST's wrap tracks toml-f at "head", which is not the toml-f tblite
  # fa8a4416 built. The two module files disagree, and gfortran stops.
  # Use tblite's toml-f so one compilation unit can use both.
  toml_pin=51a26158c6d52bbc59cb482bdd13f00d7fd032a3
  toml_dir=$cache/crest/subprojects/toml-f
  if [ ! -d "$toml_dir/.git" ]; then
    rm -rf "$toml_dir"
    git clone --depth 1 https://github.com/toml-f/toml-f "$toml_dir"
  fi
  git -C "$toml_dir" fetch --depth 1 origin "$toml_pin"
  git -C "$toml_dir" checkout -q --force FETCH_HEAD
  rm -rf "$cache/crest/build"
  tblite_pc=$(find "$dest" -name tblite.pc -print -quit)
  export PKG_CONFIG_PATH="$(dirname "$tblite_pc")"
  meson setup "$cache/crest/build" "$cache/crest" \
    --prefix="$dest" \
    --buildtype=debugoptimized \
    -Ddefault_library=shared \
    -Dla_backend=openblas \
    -Dopenmp=true \
    -DWITH_TBLITE=true \
    -Dc_link_args= \
    -Dfortran_link_args=
  ninja -j "${WATER_BUILD_JOBS:-2}" -C "$cache/crest/build"
elif [ "$format_applied" = 0 ]; then
  git -C "$cache/crest" apply --include='src/*' "$format_patch"
  ninja -j "${WATER_BUILD_JOBS:-2}" -C "$cache/crest/build"
fi
cp "$cache/crest/build/crest" "$dest/bin/crest"
cp "$cache/crest/build/libcrest.so" "$dest/lib/libcrest.so"
chmod +x "$dest/bin/crest"

tblite_so=$(find "$dest" -name libtblite.so.0.7.0 -print -quit)
tblite_lib=$(dirname "$tblite_so")
if [ ! -f "$dest/lib/libxtb_engine.so" ]; then
  gcc -shared -fPIC -o "$dest/lib/libxtb_engine.so" "$engine_src" \
    -I"$dest/include" -L"$tblite_lib" -Wl,-rpath,"$tblite_lib" -ltblite
fi

if [ ! -f "$dest/lib/libira.so" ]; then
  # The makefile's default target prints help and exits. shlib writes
  # lib/libira.so. The scored water libira is commit 82f278c6, which is
  # not the LJ38 calibration library.
  # conda-forge's static libgfortran uses local-exec TLS and cannot be
  # linked into a shared library. Keep the shared gfortran runtime, and
  # record both library directories in the rpath. The cell sets
  # LD_LIBRARY_PATH to this prefix only, so the rpath is what finds
  # lapack, openblas, and libgfortran after that prefix is searched.
  gfortran_lib=$(cd "$(dirname "$GFORTRAN")/../lib" && pwd)
  PATH="$(dirname "$GFORTRAN"):$PATH" \
    make -C "$cache/ira/src" -j1 shlib \
    F90="$GFORTRAN" \
    LIBLAPACK="-L/usr/lib/x86_64-linux-gnu -llapack -lopenblas -Wl,-rpath,/usr/lib/x86_64-linux-gnu -Wl,-rpath,${gfortran_lib}"
  cp "$cache/ira/lib/libira.so" "$dest/lib/libira.so"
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
export PATH="$(dirname "$cargo_bin"):/usr/bin:$PATH"
export CC=/usr/bin/gcc
# gcc consults LIBRARY_PATH. System ld then finds libira's lapack and
# the conda-forge libgfortran without using conda-forge's ld.
gfortran_lib=$(cd "$(dirname "$GFORTRAN")/../lib" && pwd)
export LIBRARY_PATH="/usr/lib/x86_64-linux-gnu:${gfortran_lib}"
export CARGO_TARGET_DIR="$cache/anneal-36086-target"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export IRA_LIB_DIR="$dest/lib"
(
  cd "$anneal_src"
  cargo build --release --offline --locked --example water_hexamer --features rgpot-ex,featomic,bank-rpc,ira
)
cp "$CARGO_TARGET_DIR/release/examples/water_hexamer" "$dest/bin/water_hexamer"
cp "$dest/bin/water_hexamer" "$dest/bin/water_hexamer_fair"
chmod +x "$dest/bin/water_hexamer" "$dest/bin/water_hexamer_fair"

{
  echo "environment=new"
  echo "scored_crest_bytes=109464"
  echo "scored_crest_sha256=40713e2d961d13fd58a23bb5995f3677b4c274f51ce6860ab38ddf730198121f"
  echo "scored_libcrest_sha256=0781808e15a83a8a3495ad870652e4ac91f9879ae4b99edde2dc0ce001994366"
  echo "scored_libtblite_bytes=7588192"
  echo "scored_libtblite_sha256=75ae1d12707103da5f4af620156435fbd7c0b0adb105bab29d156e13ab9b6845"
  echo "scored_libxtb_engine_sha256=750f755b32fc73f37c0eaff5fa6b1f7aea69b330893f5b93ebf7910a2b70fd63"
  echo "scored_libira_sha256=2924205efff3133bb28e44e682740597916a371b0c1982da44aef024352bc929"
  echo "scored_water_hexamer_sha256=963822955120cdf10df179450d4f79cbcb7d33319a02625a9663c1d1412fdb88"
  echo "what_crest_is=dynamically linked meson stub; libcrest.so holds the code; not a shell wrapper and not the conda-forge static binary"
  echo "what_libtblite_is=source build of tblite $tblite_commit; not the conda-forge 2728688-byte library"
  echo "tblite_commit=$tblite_commit"
  echo "crest_commit=$crest_commit"
  echo "crest_patch_sha256=$patch_sha"
  echo "crest_patch_apply=git apply --include=src/*"
  echo "crest_format_patch=workflow/molecular/crest-ancopt-format.patch"
  echo "crest_format_patch_sha256=$format_sha"
  echo "crest_format_why=commas in the ancopt and rfo progress formats; CREST CI is gfortran 11 and 12, which accept that Fortran, and gfortran 14 rejects the missing comma"
  echo "crest_toml_f=51a26158c6d52bbc59cb482bdd13f00d7fd032a3"
  echo "crest_toml_f_why=tblite fa8a4416 built this toml-f; CREST's wrap says head and that head does not match"
  echo "crest_ninja_hunk=not applied; it hard-codes the scored gcc 13 and /usr/lib/x86_64-linux-gnu/openblas-pthread link line"
  echo "anneal_water_commit=$anneal_commit"
  echo "anneal_water_tree=workspace anneal pin, not a git checkout of 3381f576"
  echo "water_patch=workflow/molecular/water-36086.patch"
  echo "water_patch_sha256=$water_patch_sha"
  echo "water_start=WATER_START_XYZ absolute coordinates; repack only when unset"
  echo "water_polish=876a2d92d0594225054eb37679918a42dd23badb behavior, opt-in WATER_POLISH_EXTERNAL=1"
  echo "water_polish_note=876a2d92 does not apply onto 36086e98; the driver behavior is ported and the search is unchanged when the variable is unset"
  echo "scored_water_xyz=e03358dd is absent and cannot be recovered"
  echo "ira_commit=$ira_commit"
  echo "ira_requires=$ira_base"
  echo "gfortran=$($GFORTRAN --version | awk 'NR==1{print}')"
  echo "scored_gfortran=GNU Fortran (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
  echo "gcc=$(gcc --version | awk 'NR==1{print}')"
  echo "rustc=$(rustc --version)"
  echo "scored_rustc=1.99.1"
  echo "meson=$(meson --version)"
  echo "openblas=$openblas"
  echo "ddx=false"
  echo "water_xyz_sha256=$(sha256sum "$root/workflow/molecular/water-v10.xyz" | awk '{print $1}')"
  echo "scored_water_xyz_sha256=e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647"
  echo "scored_water_xyz=absent from the handoff; both arms use water-v10.xyz"
  echo "water_start_patch=workflow/molecular/water-36086.patch"
  echo "isomer_dir=workflow/molecular/isomers/gfn2"
  echo "reason=gfortran, rustc, the crest link line, and ddx differ from the scored host, and the v7 start bytes are absent, so these bytes are a new environment"
  sha256sum "$dest/bin/crest" "$dest/lib/libcrest.so" "$tblite_so" "$dest/lib/libxtb_engine.so" "$dest/lib/libira.so" "$dest/bin/water_hexamer"
} > "$dest/ENVIRONMENT.txt"
(
  cd "$dest"
  sha256sum bin/crest lib/libcrest.so "$(realpath --relative-to="$dest" "$tblite_so")" lib/libxtb_engine.so lib/libira.so bin/water_hexamer ENVIRONMENT.txt
) > "$dest/SHA256SUMS"
