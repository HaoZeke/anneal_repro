# lj150_budget

Status: partial.

This folder is the input for the Snakemake rule `lj150_budget`. The force-call budget is in the measured rows. A wall-time cap is not.

## Force-call budget

Every row of the three CSVs has `budget` `4000000`. The reference column is `-893.310258`. The tolerance column is `0.001`. Recommended and derived seeds are `2000-2015` (16 rows). GMIN indices are `1-100` (100 rows).

The source README says `lj_board.rs` calls `cluster_search::search`, `Ledger::stop_below` is `reference + 0.001`, a hit returns, and a miss runs to the budget. It says `wall_seconds` is that process's elapsed time. The CSV has no timeout column and no wall-cap column. The elapsed times below are not a cap.

Call PAR-2, medians, and Wilson intervals are recomputed from these rows with the same definitions as the entropy files. z = 1.959963984540054.

| file | hits | call PAR-2 | median wall (s) | max wall (s) | median calls on hits | max calls on hits | Wilson low | Wilson high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recommended | 10/16 | 3335967.9375 | 535.652188 | 2813.43344 | 219501.5 | 2617677 | 0.3864104054550271 | 0.8151876744113636 |
| derived | 15/16 | 1786191.0625 | 626.7371745 | 2614.106275 | 844239 | 3845404 | 0.7167126242970107 | 0.9888806552353576 |
| gmin | 100/100 | 181008.77 | 5.6784285 | 39.600748 | 112051 | 789112 | 0.9630065017930143 | 1 |

The source README prints call PAR-2 `3335967.938`, `1786191.062`, and `181008.770`, and median walls `535.652188`, `626.737175`, and `5.678428`. The table above is the recomputation. The GMIN median has an even count, so it is the mean of the two central values, `5.6784285`.

## Where the rows came from

The source README names tip `da7f942298a666843fa61118fef786a0e2b73b4c`, which requires `70520413d6cae72bc8b7f9bcfcfbd7e6b8efe7ed`. Compiler recorded there: `rustc 1.88.0`. Hardware sentence: `RAYON_NUM_THREADS=1` and `OMP_NUM_THREADS=1` on every row. Six processes at a time. Host: 8-core Intel Xeon, family 6 model 207, 1 thread per core, KVM, BogoMIPS 4800.00. `nproc` reports 1 because of the cgroup quota. Processors 0-7 are online.

GMIN in that README is the published OptBench input with `EDIFF 0.001` and `MAX_NPCALL` equal to the board budget. LJ150 starts are `coords.1` through `coords.100`, not seeds 2000 onward. The GMIN binary path in that write-up is not on this machine, and these rows were not rerun.

## A different wall figure

`asebh-go-v3/walls.md` says: Lennard-Jones 150 is 50900 s. That is `10000000 * 0.005 + 900`. The same file says that product is the fallback in `optbench/runners/gmin_go.py` and that the line was introduced in `62c0d93f650b2bcf17480297c33c6a1fcc981c45`. It also says the LJ150 force cap in that runner is 10000000, and that the GMIN templates set no `timeout`. That 50900 s figure is that record. It is not the elapsed time of the rows in this folder, whose longest wall is 2813.43344 s.
