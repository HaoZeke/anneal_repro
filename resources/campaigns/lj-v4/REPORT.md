# Report

## What was asked

LJ75 at 176/200 on the previous runner still missed 200/200. Put the continuous-symmetry-measure symmetrisation of Oakley, Johnston and Wales, *Phys. Chem. Chem. Phys.* **2013**, *15*, 3965, in as a general move. Read the paper and the GMIN source. Use it in the cluster preset, inside the communicating chains. Score through `cluster_search::search`, so the two-phase Locatelli-Schoen relaxation is the one a caller gets. Rerun LJ38, LJ55, LJ75 (200 seeds), LJ98, and LJ150 if feasible. Report hits, Wilson intervals, call PAR-2, and median wall against a fresh GMIN measurement on this host and these budgets.

## Two procedures in the paper

Section 3.1 is core orbits. GMIN keyword `SYMMETRISE`. A core point group is identified, incomplete orbits outside the core are filled, and the result is quenched with no symmetry constraint during the minimisation. Table 1 uses this for the LJ75 and LJ98 rows that reach 100/100. With it, the reseeding interval that pays is about 5 basin-hopping steps for LJ75 and about 10 for LJ98. Without it, LJ75 is about `6.2e4` minimisations and `8.2e6` evaluations, and the interval that pays is about 70 steps.

Section 3.3 and the appendix are the continuous symmetry measure of Avnir. GMIN keyword `SYMMETRISECSM`, source `symmetrycsm.f90` and `CSMinit.f90`. The paper's steps are: scale so the largest radius is 1; for each group operation, assign atoms by a shortest augmenting path; with the permutations fixed, minimise the measure over a rigid orientation (angle-axis, analytic derivatives, LBFGS); basin-hop those three angles downhill, recompute permutations, and stop if the measure is below `1e-6`; average with the best rotation; unscale; then take a fixed number of downhill basin-hopping steps because the average can clash. Table 1's CSM row wins only for LJ38 (mean 4369 evaluations, 34 minimisations, 0.2 s, point group `C_i`, on the Xeon E5405). The paper says the efficiency falls with size because atoms collapse to the origin or a rotation axis, and that for the larger systems they had not found effective parameters, so the CSM results are not competitive.

The GMIN defaults in `keywords.f90` are `SYMMETRIZECSM=.FALSE.`, `CSMGP='C2'`, `CSMEPS=1e-6`, `CSMSTEPS=1`, `CSMQUENCHES=1`, `CSMMAXIT=0`, `NSYMINTERVAL=10`. `mc.F90` calls `SYMMETRYCSM` when symmetrisation is on and the quench count is a multiple of `NSYMINTERVAL`. With `CSMMAXIT=0`, `CSMMIN` returns after one gradient evaluation at a tiny random angle-axis, so the orientation search in that default is degenerate. The OptBench LJ38 CSM file sets `SYMMETRISECSM 1 CI 1.0D-6 30 1 50`, which is the parameterisation that Table 1's LJ38 row corresponds to.

The average that matches an inversion is `xhat_i = (x_i + (-I) x_partner) / 2`. The code uses `hat_i = (1/|G|) sum_g g * y_{p_g(i)}`, with `p` the assignment that minimises the squared distance from `y_i` to `g y_j`. Applying `g^{-1}` to a stored image of the permuted original returns the permuted original and is not that average.

## What landed

`src/csm.rs` is the projection. `propose` tries `C_i`, `C_5`, and `D_5h` and keeps the lowest measure. The measure chooses the group. The atom count does not. `C_5` is a subgroup of `D_5h`, so a tie stays with the earlier group. A pair closer than `SINGULAR_PAIR` (`1e-2`) is dropped. That cut is a singularity guard. The paper quenches clashes. A pair near zero blows up the Lennard-Jones energy, so this move does not quench that average.

Orientations are the three principal axes from a 3 by 3 Jacobi diagonalisation of the inertia tensor, plus one fixed one-fifth turn about the chosen axis. There is no `DPRAND` draw and no angle-axis LBFGS. That is the bit-stable substitute for `CSMSTEPS` and `CSMMAXIT`. The caller who needs the paper's orientation search does not get it from this move.

`8a4baab2` calls `propose` from the hop, on the same cadence as `NSYMINTERVAL`. The quenched average is adopted only when it is lower. The five-hop reseed is the short restart from the core-orbit half of the paper, gated by `ih_dominated` (common-neighbour fraction of `(5,5,5)` above 0.12 at cutoff 1.35) and by `packing_cna_applies` (a free monoatomic cluster). It draws on the chain generator, closes orbits with the existing `packing::on_new_basin`, projects, and adopts even if the energy rises. A new incumbent, including one the symmetry quench just produced, resets the stamp. The packing bank and the lattice growth from the previous tip stay where they were.

`C_i` alone would reinforce a centrosymmetric Mackay or icosahedral shell. Marks decahedral LJ75 is `D_5h`, which has no inversion. The library therefore contains `C_5` and `D_5h` as well as the `C_i` of the LJ38 CSM benchmark. An octahedron, whose inertia is isotropic, selects `C_i`.

## Scoring

`lj_board` is the public path. `warm_relax` in `cluster_search.rs` applies `cfg.surfaces` and then plain L-BFGS, and both phases charge the ledger. Presets with `n < 98` install `TwoPhase::relative(0.7, 1.0)`. LJ98 and LJ150 do not. Phase two's energy is the plain pair energy. `stop_below` is honoured inside the minimiser, so a hit's charged count is the calls to the stop.

`lj_gate.rs` is the plain `optimize_with_gradient` ablation. Its v3 counts are in the previous handoff. This round did not rerun them.

## Misses

LJ38, LJ55, and both LJ75 arms have no misses. The LJ75 rows that the previous runner left on the Mackay shelf, including derived seed 2000, are hits. Derived seed 2000 takes 11380 calls.

LJ98 derived seed 2026: best `-542.836785`, 0.828576 above `-543.665361`, 4000000 calls, wall 877.703285 s.

LJ98 recommended seed 2046: best `-543.642957`, 0.022404 above the reference, 4000000 calls, wall 868.429715 s. The same energy, to the printed digits, was a recommended miss on the previous runner at other seeds. The tolerance is 0.001, so 0.022 above the reference is a miss.

LJ150 derived seed 2012: best `-883.690750`, 9.619508 above `-893.310258`, 4000000 calls, wall 2614.106275 s.

LJ150 recommended, all at 4000000 calls:

| Seed | Best | Above the reference | Wall (s) |
| ---: | --- | ---: | ---: |
| 2001 | -884.736594 | 8.573664 | 2639.730150 |
| 2002 | -883.018907 | 10.291351 | 2813.433440 |
| 2004 | -882.521650 | 10.788608 | 2685.223152 |
| 2006 | -884.681140 | 8.629118 | 2727.208015 |
| 2008 | -882.382486 | 10.927772 | 2668.392287 |
| 2014 | -884.414105 | 8.896153 | 2749.438935 |

These LJ150 misses are several energy units above the reference. They are not a near miss of the deposited minimum.

## Fresh GMIN

The current Wales svn tree in `/tmp/gmin-src` does not match its makefile: `countatoms.F90` uses an Amber 20 module the makefile does not build, and `commons_moves.f90` is missing from the object list. That build stopped there.

The binary that was measured is the 2014 OptBench source, `https://optbench.org/codes/wales-27058.tar.bz2`, extracted under `/tmp/gmin-2014`. `gfortran` 13.3.0 rejected `biased_torsional_sampling.f90` because two slices of length 1 were assigned to length-3 vectors (`3*(a-1)+1:3*(a-1)+1`). The end index in that build tree was changed to `+3`. The routine is not on these Lennard-Jones data files. `make` then exited 0. The binary is `/tmp/gmin-2014/wales/GMIN/bin/GMIN`.

`OMP_NUM_THREADS=1`. Two GMIN processes at a time, while the board used six. The data files in `gmin-data/` are the published files plus `EDIFF 0.001` and `MAX_NPCALL`. The published `EDIFF` is 0.003, and `ECONV` defaults to 0.02. `EDIFF` assigns `ECONV`. The hit test here is the printed `saveit> Energy` against `reference + 0.001`, which is the same bar as the board. Every GMIN row hit. The largest `best - reference` in each table is `1.2e-5` for LJ38 CSM, `1.0e-5` for LJ38 core orbits, `1.92e-4` for LJ75, `1.76e-4` for LJ98, and `3.55e-4` for LJ150.

The comparison is the same call cap and the same host. It is not the same starts. The board draws `random_cluster` inside `cluster_search`. GMIN starts from the OptBench coordinates, which are minimised structures. LJ75 derived's call PAR-2 is 27107 against GMIN core-orbit 58030, with median walls 1.073 s and 1.029 s. LJ98 derived's call PAR-2 is 1313909 against GMIN 241942, and the board has one miss in 48. LJ150 core-orbit GMIN is 100/100 with call PAR-2 181009 and median wall 5.678 s. The board is 15/16 derived and 10/16 recommended, with misses at the full 4e6 calls.

## Gates

Recorded in `README.md`. The tip those tests ran on is `da7f9422`. No commit was added after that run.
