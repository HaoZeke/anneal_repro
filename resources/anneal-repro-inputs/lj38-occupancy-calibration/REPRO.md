# lj38_occupancy_calibration

Status: complete.

This folder is the input for the Snakemake rule `lj38_occupancy_calibration`. The pairs, the signature, and the fitted radius come from one run of `lj_census_calibration` on anneal develop `3381f5763f54a2eba142ac5d7eeed261bae57b28`. The point file is the published Cambridge geometry and was not read by that command.

## Command

```
RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  lj_census_calibration 38 200 3800000 0.01 lj38.jsonl lj38.json
```

Those six arguments are the example's usage: `N PAIRS BASE_SEED SIGMA PAIRS_JSONL SIGNATURE_JSON`. The base seed `3800000` is the size-38 entry in `scripts/elja_submit_jcc_calibration.sh`. The pair count 200 and sigma 0.01 are that script's defaults. The example rejects a pair count below 100. The binary is `binaries/lj_census_calibration`, sha256 `eaf025d6e81d1076fd65a1ab155911007d599ab67c3716b12181e79cac073541`, 965232 bytes. It was built with `cargo +1.88.0 build --release --example lj_census_calibration --features ira`. `RUSTFLAGS` was unset. The example's required feature is `ira` only, so featomic was off. The signature's descriptor schema is `anneal-universal-pes` version 2.

The run started at 2026-10-26T22:54:47Z and the process wrote its end stamp at 2026-10-26T22:55:10Z. Exit 0. Standard error was empty. `calibration-stdout.txt` is the standard output:

```
CALIBRATION_OK lj38 pairs=200 attempts=248 signature=3eca1eff13e76455f08b747bc44d16c7cec151c3bd20b6a12226f845ae040ee5 same_tail=2.166e-7 distinct_tail=1.829e-2 two_sample_radius=6.294e-5
```

That line rounds the radius. The fitted value is the signature token below.

## Fitted radius

`lj38.json` is the signature file, copied as the process wrote it. `lj38.jsonl` has 200 lines, pair ids `lj38-pair-0000` through `lj38-pair-0199`. The signature records 248 attempts, 18 source rejections, 0 quench rejections, and 30 identity rejections. Source density `6.99999999999999956e-1`, minimum separation `8.49999999999999978e-1`, perturbation sigma `1.00000000000000002e-2`, base seed 3800000.

The two-sample block, copied from that file:

| field | token |
| --- | --- |
| same_tail | `2.16629351691448827e-7` |
| distinct_tail | `1.82862676467555087e-2` |
| census_radius | `6.29391953012823502e-5` |
| same_count | 200 |
| distinct_count | 200 |

`src/catalog/calibration.rs` defines `census_radius` as the geometric mean of the nearest-rank 0.99 same-minimum tail and the nearest-rank 0.01 distinct-minimum tail. Distinct means an absolute energy difference above `1e-7`. The stdout rounding `6.294e-5` is not a second fit.

## IRA

Public upstream master of `https://github.com/mammasmias/IterativeRotationsAssignments` is `4bb1319042d22181a7d86e342f809c055122865f`. That is the commit that was built. `libira.so` in this folder is that build, sha256 `c823944120a7d2cc536a23982fbefb7f75c6adef6d5689944405e1275453e583`, 781208 bytes. `nm` defines `libira_match` and `libira_try_mat`. The dynamic libraries are `libgfortran.so.5`, `libm.so.6`, `libgcc_s.so.1`, and `libc.so.6`.

The upstream `src/Makefile` default flags are `-Ofast -march=native -ffast-math` and `LIBLAPACK=-llapack`. An empty `LIBLAPACK` does not select the in-tree copy: `ifndef LIBLAPACK` is false when the variable is set empty, and `?=` fills it when it is unset. This build compiled `lap_local/lap.f` with `-fPIC -O0 -funroll-loops -g`, which is that Makefile's rule for `lap.o`, and compiled the other units with `-fPIC -cpp -O3 -ffree-line-length-512 -funroll-loops`. No OpenMP. Compiler: `GNU Fortran (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`. Version macros were `STRVERSION=2.2.0` and `DATEVERSION=20250911` from `version.txt`.

`rustc 1.88.0 (6b00bc388 2025-06-23)`. Hardware of this run: Intel Xeon family 6 model 173 stepping 1, 8 cores, 1 thread per core, 1 socket, 2700 MHz, cache 491520 KB, BogoMIPS 5400, KVM.

Cargo.lock pins used by that build: eindir-core `f3c42130bb389ba6cd6e4cfdc8b2e182f4a764e9`, rgmin `20832fd169932a1cd0d47ac84dc77fa9b435f940`, rgsaddle `84fe96bfc1ed163379c0af8bd664b74bf71407d1`, potlib `386c0342e008903472925ad78f8f32a91db51e14`, linkcell `a46717c564d01ea4f3dab09c07bd2d215290b2ab` and `2e26b83c0c9bbc07d09eb056011dd8e2cec6f4a5`.

## Point file

`lj38.points` is the published LJ38 global-minimum coordinates from `https://www-wales.ch.cam.ac.uk/~jon/structures/LJ/points/38`, the same collection `development/jcc/reference/README.org` names for the other sizes. It is 38 lines of coordinates, 2394 bytes, sha256 `61be40be128a801f1f2e8b8c7c047c87e66676d65831957424a132e95ab58454`. `lj_census_calibration` does not take a point file and does not write quenched coordinates. This radius is not a fit to `lj38.points`.
