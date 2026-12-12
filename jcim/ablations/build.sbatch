#!/usr/bin/env bash
#SBATCH --job-name=jcim-ko-build
#SBATCH --partition=128cpu_256mem
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=logs/build-%j.out
set -euo pipefail
CAMP=$HOME/ljwork/jcim-knockouts
ROOT=$CAMP/anneal
# Environment of scripts/elja_build_lj.sh, with the sysroot under the campaign.
source "$ROOT/scripts/elja_scratch.sh"
GCC=/opt/ohpc/pub/compiler/gcc/12.4.0
SYS=$CAMP/sysroot
mkdir -p "$SYS/bin"
test -x "$GCC/bin/gcc"; test -x "$GCC/bin/g++"
ln -sfn "$GCC/bin/gcc" "$SYS/bin/cc"
ln -sfn "$GCC/bin/gcc" "$SYS/bin/gcc"
ln -sfn "$GCC/bin/g++" "$SYS/bin/g++"
export PATH="${SYS}/bin:${GCC}/bin:${HOME}/.cargo/bin:${PATH}"
export CC="${GCC}/bin/gcc" CXX="${GCC}/bin/g++" FC="${GCC}/bin/gfortran"
test -e "$SYS/usr-include/stdint.h"
export CFLAGS="${CFLAGS:-} -isystem $SYS/usr-include"
export CXXFLAGS="${CXXFLAGS:-} -isystem $SYS/usr-include"
export LIBRARY_PATH="${SYS}:${GCC}/lib64:/usr/lib64:${LIBRARY_PATH:-}"
test -x /usr/bin/ld
ln -sfn /usr/bin/ld "$SYS/bin/ld"
export RUSTFLAGS="${RUSTFLAGS:-} -C linker=${GCC}/bin/gcc -C link-arg=-B${SYS} -C link-arg=-B${SYS}/bin -L ${SYS} -C link-arg=-lgcc"
export LD_LIBRARY_PATH="${GCC}/lib64:${LD_LIBRARY_PATH:-}"
echo "host=$(hostname) job=$SLURM_JOB_ID partition=$SLURM_JOB_PARTITION"
lscpu | grep -E "Model name" || true
echo "rustc=$(rustc +1.88.0 --version)"
echo "gcc=$(gcc --version | head -1)"
cd "$ROOT"
echo "commit=$(cat "$CAMP/SOURCE_COMMIT")"
PFILES="examples/h2h_gmin_proof.rs examples/h2h_morse.rs src/methods/cluster_hopping.rs"
sha256sum $PFILES | tee "$CAMP/identity/src_unpatched.sha256"
elja_enter_scratch
trap elja_leave_scratch EXIT
rsync -a --exclude target "$ROOT/" "$ELJA_SCRATCH/src/"
cd "$ELJA_SCRATCH/src"
mkdir -p "$CAMP/bin" "$CAMP/identity"
T=$CARGO_TARGET_DIR/release/examples
# 1. Unpatched drivers.
cargo +1.88.0 build --offline --locked --release -j 32 --example h2h_gmin_proof --example h2h_morse
for e in h2h_gmin_proof h2h_morse; do elja_publish "$T/$e" "$CAMP/bin/$e.unpatched"; done
# 2. Patched set.
# No git or patch on the compute image: mkpatch.py is the edit that produced nosym.patch.
python3 "$CAMP/mkpatch.py"
sha256sum $PFILES | tee "$CAMP/identity/src_patched.sha256"
cargo +1.88.0 build --offline --locked --release -j 32 --example h2h_gmin_proof --example h2h_morse --example h2h_seed
for e in h2h_gmin_proof h2h_morse h2h_seed; do elja_publish "$T/$e" "$CAMP/bin/$e"; done
du -sh "$CARGO_TARGET_DIR" | tee "$CAMP/identity/target_dir_size.txt"
cd "$CAMP"
sha256sum bin/* | tee "$CAMP/identity/BUILD_SHA256SUMS"
ldd bin/h2h_gmin_proof
# 3. Identity check: switch unset, patched against unpatched.
cd "$ROOT"
unset H2H_NOSYM H2H_KNOCKOUT
for seed in 2000 2001 2002 2003; do
  for v in unpatched patched; do
    b=$CAMP/bin/h2h_gmin_proof; [[ $v == unpatched ]] && b=$b.unpatched
    "$b" run lj38 $seed | sed -n 2p | awk -v v=$v -F, '{print v","$0}' >>"$CAMP/identity/lj38_$v.csv"
    b=$CAMP/bin/h2h_morse; [[ $v == unpatched ]] && b=$b.unpatched
    "$b" run m38r6 $seed | sed -n 2p | awk -v v=$v -F, '{print v","$0}' >>"$CAMP/identity/m38r6_$v.csv"
  done
done
cat "$CAMP"/identity/*.csv
echo BUILD_OK
