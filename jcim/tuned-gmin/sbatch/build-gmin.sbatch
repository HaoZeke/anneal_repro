#!/bin/bash
#SBATCH -J jcim-build-gmin
#SBATCH -p cpu
#SBATCH -c 2
#SBATCH --mem=1600M
#SBATCH -t 01:00:00
#SBATCH -o $CAMPAIGN/slurm-logs/build-gmin-%j.out
# GMIN from the public snapshot of 2026-12-12, panel patches plus the TIP4P timer.
set -euo pipefail
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
export GMIN_PANEL_WORK=$C/work
export GMIN_SOURCE_ROOT=$C/src
export GMIN_PANEL_H2H_PATCH=$C/h2h-gmin-20261212.patch
export GMIN_PANEL_BUNDLED_BLAS=1
export GMIN_PANEL_EXTRA_PATCHES=$C/src/scripts/tip4p_h2h/newtip-timer.patch
bash "$C/harness/scripts/gmin_panel/build_gmin.sh" --tarball "$C/dl/svn.tar.bz2.public-20261212"
cat "$C/work/gmin-source.txt"
rec=$C/build-record.txt
cp -f "$rec" "$C/build-record.anneal-only.txt"
{
  grep -v '^gmin_\|^gfortran=' "$C/build-record.anneal-only.txt"
  echo "gmin_svnrev=$(cat "$C/work/gmin-src/wales/GMIN/source/SVNREV")"
  echo "tarball_sha256=$(sha256sum "$C/dl/svn.tar.bz2.public-20261212" | cut -d' ' -f1)"
  echo "gmin_snapshot=2026-12-12 (http://www-wales.ch.cam.ac.uk/svn.tar.bz2, Last-Modified Sat, 12 Dec 2026 03:01:22 GMT)"
  echo "panel_svnrev=aac1548a8aec13b53ad12a8d6904625081685d2e"
  echo "superseded_pin_svnrev=9cbec1a446352bc9ef064bd2b1a5767194655919"
  echo "superseded_pin_tarball_sha256=ec5730d5e27fd5c1ac142360278abc62bd3c7dbea8686c9a2dc9de817b58b776"
  echo "cmake=$(grep ^cmake= "$C/work/gmin-source.txt" | cut -d= -f2-)"
  echo "cmake_version=$(cmake --version | head -1)"
  echo "gfortran=$(gfortran -dumpfullversion)"
  grep '^patch=\|^cap=\|^linked=\|^build_key=' "$C/work/gmin-source.txt" | sed 's/^/gmin_/'
  echo "gmin_build_job=$SLURM_JOB_ID (the build host, -c 2 --mem=1600M)"
  echo "gmin_binary_sha256=$(sha256sum "$C/work/bin/GMIN" | cut -d' ' -f1)"
} > "$rec.new"
mv "$rec.new" "$rec"
cat "$rec"
