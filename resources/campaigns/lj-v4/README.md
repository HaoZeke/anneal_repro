# LJ75 / LJ98 continuous-symmetry handoff

Tip `da7f942298a666843fa61118fef786a0e2b73b4c` on `fix/lj-csm-move`. The bundle requires `70520413d6cae72bc8b7f9bcfcfbd7e6b8efe7ed`. These four commits have author and committer Rohit Goswami `<rgoswami@ieee.org>`, empty trailers, and `%G?` = `N`.

| Commit | Subject | Diff |
| --- | --- | --- |
| `c4285a36` | feat(csm): average a point set onto a point group | 2 files, +226 |
| `a75880db` | feat(csm): choose C_i, C_5, or D_5h by the measure | 1 file, +287 / -2 |
| `8a4baab2` | feat(hop): quench the CSM average inside the chain | 3 files, +137 / -12 |
| `da7f9422` | fix(test): keep the ladder counts off the symmetry move | 1 file, +11 / -4 |

Together that is 6 files, +659 / -16. `da7f9422` is the stale ladder test. `recommended` and `communicating` now quench a symmetry average every ten quenches and reseed an icosahedral plateau after five hops, so the old rise counts and the hop-32 fill no longer match. The test turns the move off and keeps measuring the ladder.

Nothing was pushed, no pull request was opened, and no comment was posted. The branch name is `fix/lj-csm-move`.

The request described a change of +20821 / -2081 across 244 files. From `adfcec345f6f021f335df2ded3cb842c1edcfd4d` to this tip the span is 43 commits and 173 files, +11121 / -885. That history was already on the branch. It was not rewritten. This handoff is the four commits above.

`paper_controls::HIT` is `0.001`. The behaviour note is `docs/newsfragments/+csm-symmetrise.added.rst`.

`cargo test --release --no-fail-fast` with rustc 1.88.0 exited 0. The library tests were 1063 passed in 48.22 s. Summing every `test result` line gives 1827 passed and 0 failed. `pytest pytest/` after `maturin develop --release`, with `PYTHONPATH=/workspace`, was 1197 passed, 121 skipped, 0 failed, 6.67 s. Optional extras are not installed here, so this collection is smaller than a 1273-test run.

## What the search does

`recommended` and `communicating` set `ContinuousSymmetry::Measure { interval: 10, reseed_hops: 5 }`. `derived` inherits `recommended`. `for_cluster` stays off. A rigid chart sets the move off.

Inside the hop, every tenth quench projects the live coordinates onto `C_i`, `C_5`, and `D_5h` and quenches the lowest average whose closest pair is at least `1e-2`. The chain adopts that quench only when it is lower. The projection draws no random number. Orientations are the principal axes of the inertia tensor and one fixed one-fifth turn.

On an icosahedral plateau that has not deepened the incumbent for five hops, the chain draws `random_cluster` from its own stream, closes core orbits, projects, quenches, and adopts the result even when the energy is worse. That clock is five hops. It is not `restart_patience`.

`cluster_search::search` is the scorer. Its relaxation is `warm_relax`: for `n < 98` the preset's `TwoPhase::relative(0.7, 1.0)` surface runs, then plain L-BFGS. LJ98 and LJ150 have an empty surface list, so the same entry relaxes plain Lennard-Jones. The reported energy is the plain Lennard-Jones energy.

`lj_gate.rs` calls `optimize_with_gradient` with a plain closure. That path ignores `cfg.surfaces`. It is the ablation from the previous handoff, and this round did not rerun it. On that runner, LJ75 derived was 176/200 and LJ75 recommended was 174/200, seeds 2000-2199, budget 4e6.

## How the boards were scored

`lj_board.rs` calls `cluster_search::search` with one seed. `Ledger::stop_below` is `reference + 0.001`. A hit returns. A miss runs to the budget. `wall_seconds` is that process's elapsed time: time to the hit, or time to the budget.

`RAYON_NUM_THREADS=1` and `OMP_NUM_THREADS=1` on every row. Six processes at a time. Host: 8-core Intel Xeon, family 6 model 207, 1 thread per core, KVM, BogoMIPS 4800.00. `nproc` reports 1 because of the cgroup quota. Processors 0-7 are online.

Call PAR-2 is the mean, over the seeds, of `force_to_hit` on a hit and `2 * budget` on a miss. The median is `statistics.median` (the mean of the two central values when the count is even). Wilson intervals use z = 1.959963984540054, centre `(p + z^2/(2n)) / (1 + z^2/n)`, margin `z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n)`, clamped to [0, 1]. On a stated 200/200 the same formula gives 0.981155 to 1.000000.

LJ55 is not in `paper_controls`. Its budget is 400000, the LJ38 paper budget. LJ150 is 16 seeds, 2000-2015, budget 4e6.

LJ75 derived seed 2000, budget 4e6, was repeated at `RAYON_NUM_THREADS=1`. The campaign row and the repeat match on every field except `wall_seconds` (0.387099 s and 0.345582 s). Both have best `-397.491854`, 11380 calls, digest `0d16a4ef5fda5373e07b0322becddbea6861a97974d04bd37781c0a6c7ac1fc4`.

From 15:11 UTC the GMIN campaign used two cores on the same host. LJ38, LJ55, and LJ75 had already finished. LJ98 walls overlap that campaign. A split at 15:11 gives derived median walls 209.558 s (19 rows) and 205.538 s (29 rows), and recommended 84.574 s (20) and 104.369 s (28). Call counts do not depend on the overlap. GMIN had exited before most LJ150 rows. GMIN's own walls overlap the LJ98 board.

## Boards

Reference energies, Cambridge Cluster Database: LJ38 `-173.928427`, LJ55 `-279.248470`, LJ75 `-397.492331`, LJ98 `-543.665361`, LJ150 `-893.310258`. Hit means `best <= reference + 0.001`.

| Board | Seeds | Budget | Hits | Wilson 95% | Call PAR-2 | Median wall (s) | Median calls on hits | Digest |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| LJ38 recommended | 2000-2071 | 400000 | 72/72 | 0.949349 to 1.000000 | 805.597 | 0.005281 | 726.0 | `f11e2d801ba271b6e5873360a9e9af3e805eb3dae9393d8d0aa403e81c4054a8` |
| LJ38 derived | 2000-2071 | 400000 | 72/72 | 0.949349 to 1.000000 | 813.375 | 0.004803 | 694.5 | `cf3947a13625df54b87805bde07e59ceec7d1db76bea1852cb934178cbe052bb` |
| LJ55 recommended | 2000-2047 | 400000 | 48/48 | 0.925900 to 1.000000 | 17128.583 | 0.411608 | 13051.0 | `20c980c29c0731a0e5cb57b1d415ee20679b074007ce8e9160879d3a14b5bd2a` |
| LJ55 derived | 2000-2047 | 400000 | 48/48 | 0.925900 to 1.000000 | 21955.083 | 0.512822 | 18779.0 | `82deeca1b076ae1d1680521cd04b19fa8825e75183c2f68215b1e9d25a456ca9` |
| LJ75 recommended | 2000-2199 | 4000000 | 200/200 | 0.981155 to 1.000000 | 32363.980 | 1.425179 | 28593.5 | `c6ea56e5733fdfbd92a74ba6ad9992a93d48dee9e5f89ae567b1139f56f08d61` |
| LJ75 derived | 2000-2199 | 4000000 | 200/200 | 0.981155 to 1.000000 | 27107.045 | 1.073491 | 19974.0 | `0d16a4ef5fda5373e07b0322becddbea6861a97974d04bd37781c0a6c7ac1fc4` |
| LJ98 recommended | 2000-2047 | 4000000 | 47/48 | 0.891008 to 0.996313 | 928259.958 | 98.127054 | 450877.0 | `36d890610feebf3fd90a248e0582b138ad3b8af03ae8de346cbcb17e3f156ef9` |
| LJ98 derived | 2000-2047 | 4000000 | 47/48 | 0.891008 to 0.996313 | 1313909.104 | 207.548284 | 1004317.0 | `1c82ef9d6b70ded1e431180a0fb32fa082c8a7cf3c5efe29f732cb7d271ff5c0` |
| LJ150 recommended | 2000-2015 | 4000000 | 10/16 | 0.386410 to 0.815188 | 3335967.938 | 535.652188 | 219501.5 | `c1a1bf2637cb4e960f4b262ff7cf0b6e4d8a22352d3a2a9ffbb5ba16dce8ddb2` |
| LJ150 derived | 2000-2015 | 4000000 | 15/16 | 0.716713 to 0.988881 | 1786191.062 | 626.737175 | 844239.0 | `19312c22b3e7a25721d666c9161e80079888d7ed87480d1cff94c52c4b8243d0` |

Call ranges on hits: LJ38 recommended 105 to 2385. LJ38 derived 105 to 2490. LJ55 recommended 672 to 82308. LJ55 derived 672 to 104649. LJ75 recommended 1562 to 170570. LJ75 derived 1684 to 138265. LJ98 recommended 5515 to 3413033. LJ98 derived 6599 to 3722238. LJ150 recommended 5499 to 2617677. LJ150 derived 22936 to 3845404.

The printed LJ75 energies sit between 0.000274 and 0.001000 above `-397.492331`. The hit flag is computed before the six-decimal print. Seed 2112 derived prints `-397.491331`, on the printed boundary, and the flag is a hit. These are the Marks minimum inside the tolerance, not the Mackay shelf at about `-396.282`.

## GMIN, this host, this budget

Binary built here from the OptBench tarball `wales-27058.tar.bz2` (Last-Modified 7 Aug 2014), the code the LJ38 OptBench entries cite. Compiler: GNU Fortran 13.3.0, `-O2`. The build note is in `REPORT.md`.

Each data file is the published OptBench file with two edits: `EDIFF 0.001`, so the target window matches this tolerance, and `MAX_NPCALL` equal to the board budget (400000 for LJ38, 4000000 otherwise). Every run hit inside that cap, so call PAR-2 is the mean of the calls on the `Target hit` line. Starts are the OptBench coordinates, not seeds 2000 onward. LJ38 is the 100 deposited xyz files, indices 0-99. LJ75 is `coords.1` through `coords.200`. LJ98 and LJ150 are `coords.1` through `coords.100`. LJ55 has no OptBench GMIN input and was not run.

LJ38 was run twice: `SYMMETRISECSM` (`lj38-csm`) and core-orbit `SYMMETRISE` (`lj38-sym`). LJ75, LJ98, and LJ150 use the published `SYMMETRISE` files. Those are the core-orbit runs. They are not the CSM appendix.

| GMIN input | Starts | Budget cap | Hits | Wilson 95% | Call PAR-2 | Median wall (s) |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| LJ38 CSM | 0-99 | 400000 | 100/100 | 0.963007 to 1.000000 | 6888.150 | 0.040518 |
| LJ38 core orbits | 0-99 | 400000 | 100/100 | 0.963007 to 1.000000 | 22554.760 | 0.078226 |
| LJ75 core orbits | 1-200 | 4000000 | 200/200 | 0.981155 to 1.000000 | 58029.630 | 1.028523 |
| LJ98 core orbits | 1-100 | 4000000 | 100/100 | 0.963007 to 1.000000 | 241942.250 | 4.179239 |
| LJ150 core orbits | 1-100 | 4000000 | 100/100 | 0.963007 to 1.000000 | 181008.770 | 5.678428 |

Oakley, Johnston and Wales, *Phys. Chem. Chem. Phys.* **2013**, *15*, 3965, Table 1, is a different measurement: 100 random starts in a sphere of radius 3, no call cap, Intel Xeon E5405 at 2.00 GHz. Their LJ38 CSM mean is 4369 evaluations and 0.2 s. Their LJ75 core-orbit mean is 50229 evaluations and 4.2 s. Their LJ98 core-orbit mean is 109753 evaluations and 18.5 s. Those figures are not timings from this host.

Details, the misses, and the distinction between the CSM projection and the core-orbit restart are in `REPORT.md`.
