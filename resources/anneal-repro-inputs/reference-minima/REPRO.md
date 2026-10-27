# reference_minima

Status: complete.

This folder is the input for the Snakemake rule `reference_minima`. The numbers are the stdout of the three binaries in `binaries/`. Those binaries were built from the v3 commits, executed, and stored here. The logs in `logs/` are that stdout. A byte-identical copy was executed, because the handoff store rejects an executable mode bit; the stored file and the executed file have the same sha256.

## Build

rgpot develop is `a928c5336b35acb06a80cd2f48c6e97a3a2fa91a`. The three v3 commits are not ancestors of that develop commit. `25e869fbee670bbee11a8eb6a2c8d2d911904a91` is an ancestor, and it is the prerequisite of the Stillinger-Weber and Tersoff bundles.

| potential | commit | bundle sha256 |
| --- | --- | --- |
| Stillinger-Weber | `ce0fce17813b71773a7121ead63435bac00f6ab8` | `fe796b97cdd8f6a0204cbdb03d11f4260cf1dc86c9228fe2e34ab094e3913ebb` |
| Tersoff | `505f9fcb81993c74d5a9915bfe207198e04f901a` | `151c5de9097d274aef0607f65b3fcd7e0e477df201da9ff170cf3e9f86a67d1c` |
| Sutton-Chen | `d9a1b24be6afd46ab4b904081ea77abb1d018bf3` | `e383042a0d215fc6ebf749ce5dc5c6775d7e4f21621a4a52c5439786d40f402a` |

Compiler: `g++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`. Flags: `-std=c++20 -O2 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror`, include path `CppCore`, no OpenMP. `build.sh` is that command. Translation units are the potential sources, `HalfShell.cc`, `HalfShellWalk.cc`, `MinimumImage.cpp`, `exact_fma_hw.cc`, and `exp.cc` for Stillinger-Weber and Tersoff. Sutton-Chen links `SuttonChenPot.cc`, `SuttonChenScales.cc`, `MinimumImage.cpp`, `exact_fma_hw.cc`, `exp.cc`, and the driver. `nm` on the stored binaries defines `StillingerWeberSi::energyAndGradient`, `TersoffSiC::energyAndGradient`, `rgpot_sutton_chen_force`, and `rgpot::sutton_chen_scales`.

| binary | bytes | sha256 |
| --- | --- | --- |
| `sw_minima` | 156448 | `1af2584e2faffce5519f294d18897a8ad94324b8fecd9aae319a63b99b55db83` |
| `tersoff_minima` | 169840 | `c837b01554162d0ae94f12458e1da2c6186f6b4e5a00b79f2669dcdeac9fa7b7` |
| `sc_minima` | 203400 | `bc0ee352e7a47ac5da56e1a22bb9da91f346417b2459722289a6a0f1f87e7818` |

Dynamic libraries: `libstdc++.so.6`, `libm.so.6`, `libgcc_s.so.1`, `libc.so.6`, and `ld-linux-x86-64.so.2`.

Hardware of this run: Intel Xeon family 6 model 173 stepping 1, 8 cores, 1 thread per core, 1 socket, 2700 MHz, cache 491520 KB, BogoMIPS 5400, KVM.

## Stillinger-Weber silicon

The kernel header cites F. H. Stillinger and T. A. Weber, Phys. Rev. B 31, 5262 (1985), doi:10.1103/PhysRevB.31.5262. `kEpsilon` is `3.4723e-12 * 1e-7 / 1.602176634e-19` and `kSigma` is 2.0951 angstrom. The kernel note says equation (2.8) prints `-1.999993` epsilon, and that the three-body term is zero at the tetrahedral angle so the crystal is `-2` epsilon per atom. The 1985 PDF was not re-opened; those two sentences are the kernel's quotation.

The binary built the 8-atom diamond at the pair-minimum bond length and evaluated `energyAndGradient`.

| quantity | value |
| --- | --- |
| epsilon (eV) | `2.1672391959250108e+00` |
| sigma (angstrom) | `2.0951000000000000e+00` |
| pair minimum u | `1.1224620482975474e+00` |
| a0 (angstrom) | `5.4309497784052141e+00` |
| bond (angstrom) | `2.3516702373881913e+00` |
| energy (eV) | `-3.4675827134138608e+01` |
| energy per atom (eV) | `-4.3344783917673260e+00` |
| energy / epsilon | `-1.9999999999618430e+00` |
| max absolute gradient | `0.0000000000000000e+00` |

Energy at `a0 - 1e-4` is `-3.4675822572334830e+01` and at `a0 + 1e-4` is `-3.4675822574091846e+01`. `lower_than_both_neighbours` is `1`. Energy/epsilon minus the quoted `-1.999993` is `-0.0000069999618430`. Energy/epsilon minus `-2` is `0.0000000000381570`. The structure is `structures/sw/si-sw-diamond-8.xyz`.

## Tersoff silicon and carbon

The kernel header cites J. Tersoff, Phys. Rev. B 39, 5566 (1989), doi:10.1103/PhysRevB.39.5566, and the erratum Phys. Rev. B 41, 3248 (1990), doi:10.1103/PhysRevB.41.3248.2. The erratum sets carbon B to 346.74 eV and d to 4.3484. The kernel note says the fitted cohesive energies are 4.63 eV for silicon and 7.37 eV for carbon, and that the tabulated lattice constants are 5.432 angstrom and 3.5656 angstrom. `TersoffSiCTest.cc` pins the closed form at those tabulated constants to `-4.629595012655102` and `-7.370514205985597` eV/atom.

The binary scanned 401 points from 0.90 to 1.10 times the tabulated lattice constant, then refined the minimum, on the 8-atom cell.

| cell | a0 (angstrom) | eV/atom | max absolute gradient |
| --- | --- | --- | --- |
| Si tabulated | `5.4320000000000004e+00` | `-4.6295950126551038e+00` | `8.5903506530371487e-15` |
| Si minimum | `5.4320052263840672e+00` | `-4.6295950127056082e+00` | `5.5511151231257827e-17` |
| C tabulated | `3.5655999999999999e+00` | `-7.3705142059855930e+00` | `2.2204460492503131e-16` |
| C minimum | `3.5656265476888152e+00` | `-7.3705142097444405e+00` | `3.3306690738754696e-16` |

Both minima are lower than their neighbours at plus and minus `1e-6` (`si_lower_than_1em6_neighbours` `1`, `c_lower_than_1em6_neighbours` `1`). Tabulated silicon minus the test pin is `-0.0000000000000018`. Tabulated carbon minus the test pin is `0.0000000000000040`. Tabulated silicon minus `-4.63` is `0.0004049873448962`. Tabulated carbon minus `-7.37` is `-0.0005142059855930`. Structures: `structures/tersoff/si-diamond-8.xyz` and `structures/tersoff/c-diamond-8.xyz`.

## Sutton-Chen platinum and gold

The kernel header cites Sutton and Chen, Philosophical Magazine Letters 61, 139 (1990), with `n = 10`, `m = 8`, `c = 34.408`. Doye and Wales, arXiv:cond-mat/9711038, Table I, 10-8 column, print N=38 `-10117.2454` (Oh, fcc) and N=75 `-20431.3452` (D5h). The paper uses reduced units epsilon 1 and a 1. Cagin, Dereli, Uludogan, and Tomak, arXiv:cond-mat/9709114, Table 1, columns a (angstrom), D (10^-2 eV), c, m, n: gold `4.08`, `1.27930`, `34.408`, `8`, `10`; platinum `3.92`, `1.98330`, `34.408`, `8`, `10`. No published bulk cohesive energy for this potential was in those two retrieved texts. The well depth below is the binary's fcc sum.

The cluster geometries are `inputs/pt38` and `inputs/pt75`, the deposited files at the Sutton-Chen commit. The first line of each is epsilon, c, a, n, m, all in reduced units. Relaxation follows `relax_sutton_chen.cc`: cutoff 0, nonperiodic, step starts at `1e-3 * a`, move cap `0.05 * a`, at most 20000 iterations, stop when the maximum absolute force is below `1e-8`, and halve the step when the energy does not fall. The driver also relaxes gold from the compressed scale `a_Au / a_Pt` and from `a_Au`.

| bulk | epsilon | a | nearest neighbour | well depth | fcc energy/atom |
| --- | --- | --- | --- | --- | --- |
| reduced | `1.0000000000000000e+00` | `1.0000000000000000e+00` | `5.6343336707866765e-01` | `2.9297940940620390e+02` | `-2.9297940940620390e+02` |
| Pt | `1.9833000000000000e-02` | `3.9199999999999999e+00` | `2.2086587989483770e+00` | `5.8106606267532417e+00` | `-5.8106606267532417e+00` |
| Au | `1.2793000000000001e-02` | `4.0800000000000001e+00` | `2.2988081376809641e+00` | `3.7480855845335665e+00` | `-3.7480855845335665e+00` |

Each fcc energy is below its neighbours at plus and minus `1e-4` in the nearest-neighbour distance. Platinum epsilon minus `1.98330 * 10^-2` is `0.000000000000000000`. Gold epsilon minus `1.27930 * 10^-2` is `0.000000000000000001`.

| cluster | initial | relaxed | max force | iterations |
| --- | --- | --- | --- | --- |
| reduced 38 | `-1.0117245407280501e+04` | `-1.0117245407280552e+04` | `1.8195378625351921e-05` | `1072` |
| reduced 75 | `-2.0431345181484834e+04` | `-2.0431345181484896e+04` | `7.1143005655471825e-06` | `1070` |
| Pt 38, scale a_Pt | `-2.0065532816259454e+02` | `-2.0065532816259454e+02` | `2.5494797781158013e-09` | `0` |
| Pt 75, scale a_Pt | `-4.0521486898438894e+02` | `-4.0521486898438894e+02` | `4.4533537968405312e-09` | `0` |
| Au 38, scale a_Au/a_Pt | `7.3876236095229819e+07` | `-1.2942992049534001e+02` | `2.9470852392146640e-07` | `1212` |
| Au 75, scale a_Au/a_Pt | `1.4918990490255833e+08` | `-2.6137819890673256e+02` | `2.9940977833658013e-07` | `1371` |
| Au 38, scale a_Au | `-1.2942992049533953e+02` | `-1.2942992049533953e+02` | `1.5800173689480175e-09` | `0` |
| Au 75, scale a_Au | `-2.6137819890673518e+02` | `-2.6137819890673518e+02` | `2.7599208751727389e-09` | `0` |

The reduced runs stop with maximum force above `1e-8` and with an iteration count below 20000, so the force stop did not fire. The Doye comparison uses the initial, deposited energy. Reduced 38 minus `-10117.2454` is `-0.000007280501`. Reduced 75 minus `-20431.3452` is `0.000018515166`. The kernel test accepts the deposited energy within `5e-5`, and both deltas are inside that tolerance. Platinum at scale `a_Pt` and gold at scale `a_Au` are minima at iteration 0, with maximum force below `1e-8`. Platinum 38 minus epsilon times the reduced initial energy is `-0.0000000000003636670000000`. The compressed gold relaxations finish at the gold scale-`a_Au` energies to within `4.8e-13` (N=38) and `2.62e-12` (N=75). Structures are under `structures/sutton-chen/`.
