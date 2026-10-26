# Port status

Knowledge base `docs/snakemake-kb` at `0be756ee`, on main `89552d8d`.
Search cells stay closed until `handoff/anneal-repro-inputs/` is in the tree
(`repro_inputs_ready: false`). A dry-run is not a measurement.

## Knowledge-base findings

| Finding | Result | Issue |
| --- | --- | --- |
| Do not pass `--stats`. Paper tables are rule outputs. | Applied. No profile, workflow, or CI command uses that flag. | #3523 |
| `temp()` on an input of a target rule is kept, and `temp()` is also deleted once every consumer finishes. | Applied. The workflow has no `temp()` files, so no target rule lists one. | #3537, #1271 |
| `checkpoints.get()` returns a Cartesian product. The default environment pins `snakemake-minimal ==9.22.0`. The cluster environment pins `==9.27.1`. | Both pins match `pixi.lock`. No rule calls `checkpoints.get()`, so the Cartesian product does not apply to the current DAG. | #4124 applied. #3562 not applicable. |
| Run local group members as separate jobs. | Applied. There is no `group:` directive, so each rule is its own job on the local executor and on Slurm. | #3435 |
| Do not override one imported rule. | Applied. The only import is `use rule * from repro as repro_*`. | #4238, #4147 |
| Every Snakefile ends with a newline. | Applied. `workflow/Snakefile` and every file under `workflow/**/*.smk` end with a newline. | #3918, #4269 |
| `ancient()` can hide a missing downstream seal. | Applied. `ancient()` is only on calibration JSON for `lj_ensemble`, `occupancy_ensemble`, and `ablation`. It is not used on a seal path. Those rules also take `workflow/scripts/cells.py` as an ordinary input. | #4166. #4338 was not confirmed and is not relied on. |
| No group-local `service()` or `pipe` whose consumers have wildcards. | Applied. The workflow has no `group:`, `service()`, or `pipe()`. | #4329, #4333 |
| Keep `sqlmodel` below 0.0.38. | Applied. Both Pixi features pin `sqlmodel >=0.0.37,<0.0.38`. The lock solves 0.0.37. | #4308 |
| Never set `mem` together with `mem_mb`. | Applied. Rules and profiles set `mem_mb` only. | #3421 |
| Nothing after `{exec_job}` in a jobscript. | Applied. The port ships no custom jobscript. | #316 |

## Anneal source

`config/config.yaml` pins the public runner to
`https://github.com/HaoZeke/anneal` at
`3381f5763f54a2eba142ac5d7eeed261bae57b28` (tree
`6a04394260ce3a593b1927efda8b0f708c6d1375`). `anneal_runner` clones that
commit and builds `lj_cluster_search` with `--features bank-rpc`. Cargo 1.88
produced that example. Its sha256 is
`a75cc25553b01adf5c241d11b150eceafdc3036d50772d9656a7063b16c162da`.
`water_hexamer` is not built: the `ira` feature needs `IRA_LIB_DIR`, which
is not in this tree. Search rules do not call the built binary.

The thin `anneal-3381f576.bundle` is not a build source. It remains in the
water-v7 handoff because `SHA256SUMS` lists it. Parent `33d553a5` is not
required.

The vendored snapshot pin stays `4e11d29b375fb31bbd50f9c396e9e3124e6075b2`.
`anneal/scripts/elja_jcc_lj_ensemble.sh` no longer falls back to `$HOME`.
The two campaign-source manifests record that edited file. The hard-LJ patch
itself is unchanged.

## How to read a seal

`reproduced` means the numbers were recomputed from a committed CSV and
matched the lock. The search was not launched. `verified-from-handoff` means
the file's digest matched and the numbers were not recomputed here.
`absent` means the CSV or the run is not in this tree. `cli_recorded` is a
command ledger with no result rows.

## Water table and figure

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| Paired median (anneal minus CREST) | `repro_campaign_execution` `water-v7/water_v7_bootstrap` | `results/campaigns/water-v7/water_v7_bootstrap/` | reproduced |
| Figure `water_gap.svg` | `paper_tables` | `results/paper/` | reproduced |
| Window 1 (v6) | `repro_campaign_execution` `water-v7/water_v6_window` | `results/campaigns/water-v7/water_v6_window/` | verified-from-handoff |
| Window 2 | `repro_campaign_execution` `water-v7/water_v7_window2` | `results/campaigns/water-v7/water_v7_window2/` | verified-from-handoff |
| Window 3 | `repro_campaign_execution` `water-v7/water_v7_window3` | `results/campaigns/water-v7/water_v7_window3/` | verified-from-handoff |
| v4 anneal | `repro_campaign_execution` `water-v7/water_v4_anneal` | `results/campaigns/water-v7/water_v4_anneal/` | absent |
| v4 CREST | `repro_campaign_execution` `water-v7/water_v4_crest` | `results/campaigns/water-v7/water_v4_crest/` | absent |
| v5 anneal | `repro_campaign_execution` `water-v7/water_v5_anneal` | `results/campaigns/water-v7/water_v5_anneal/` | absent |
| v5 CREST | `repro_campaign_execution` `water-v7/water_v5_crest` | `results/campaigns/water-v7/water_v5_crest/` | absent |
| Water-handoff LJ38 recommended CSV | `repro_campaign_execution` `water-v7/lj38_recommended` | `results/campaigns/water-v7/lj38_recommended/` | verified-from-handoff |
| Water-handoff LJ75 recommended CSV | `repro_campaign_execution` `water-v7/lj75_recommended` | `results/campaigns/water-v7/lj75_recommended/` | verified-from-handoff |

## LJ library boards

These recompute hits, PAR-2, and the README median from the handoff CSV.
The per-seed `lj_cell` rules are a different row and stay absent.

v4 CSVs match that handoff's `SHA256SUMS`. v5's `SHA256SUMS` lists bundles
only; each CSV is locked by its declared sha256.

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| v4 LJ38 recommended | `repro_campaign_execution` `lj-v4/v4_lj38_recommended` | `results/campaigns/lj-v4/v4_lj38_recommended/` | reproduced |
| v4 LJ38 derived | `repro_campaign_execution` `lj-v4/v4_lj38_derived` | `results/campaigns/lj-v4/v4_lj38_derived/` | reproduced |
| v4 LJ55 recommended | `repro_campaign_execution` `lj-v4/v4_lj55_recommended` | `results/campaigns/lj-v4/v4_lj55_recommended/` | reproduced |
| v4 LJ55 derived | `repro_campaign_execution` `lj-v4/v4_lj55_derived` | `results/campaigns/lj-v4/v4_lj55_derived/` | reproduced |
| v4 LJ75 recommended | `repro_campaign_execution` `lj-v4/v4_lj75_recommended` | `results/campaigns/lj-v4/v4_lj75_recommended/` | reproduced |
| v4 LJ75 derived | `repro_campaign_execution` `lj-v4/v4_lj75_derived` | `results/campaigns/lj-v4/v4_lj75_derived/` | reproduced |
| v4 LJ98 recommended | `repro_campaign_execution` `lj-v4/v4_lj98_recommended` | `results/campaigns/lj-v4/v4_lj98_recommended/` | reproduced |
| v4 LJ98 derived | `repro_campaign_execution` `lj-v4/v4_lj98_derived` | `results/campaigns/lj-v4/v4_lj98_derived/` | reproduced |
| v4 LJ150 recommended | `repro_campaign_execution` `lj-v4/v4_lj150_recommended` | `results/campaigns/lj-v4/v4_lj150_recommended/` | reproduced |
| v4 LJ150 derived | `repro_campaign_execution` `lj-v4/v4_lj150_derived` | `results/campaigns/lj-v4/v4_lj150_derived/` | reproduced |
| v5 LJ38 recommended | `repro_campaign_execution` `lj-v5/v5_lj38_recommended` | `results/campaigns/lj-v5/v5_lj38_recommended/` | reproduced |
| v5 LJ38 derived | `repro_campaign_execution` `lj-v5/v5_lj38_derived` | `results/campaigns/lj-v5/v5_lj38_derived/` | reproduced |
| v5 LJ55 recommended | `repro_campaign_execution` `lj-v5/v5_lj55_recommended` | `results/campaigns/lj-v5/v5_lj55_recommended/` | reproduced |
| v5 LJ55 derived | `repro_campaign_execution` `lj-v5/v5_lj55_derived` | `results/campaigns/lj-v5/v5_lj55_derived/` | reproduced |
| v5 LJ75 recommended | `repro_campaign_execution` `lj-v5/v5_lj75_recommended` | `results/campaigns/lj-v5/v5_lj75_recommended/` | reproduced |
| v5 LJ75 derived | `repro_campaign_execution` `lj-v5/v5_lj75_derived` | `results/campaigns/lj-v5/v5_lj75_derived/` | reproduced |
| v5 LJ98 recommended | `repro_campaign_execution` `lj-v5/v5_lj98_recommended` | `results/campaigns/lj-v5/v5_lj98_recommended/` | reproduced |
| v5 LJ98 derived | `repro_campaign_execution` `lj-v5/v5_lj98_derived` | `results/campaigns/lj-v5/v5_lj98_derived/` | reproduced |

`lj_cell` for LJ13, LJ38, LJ55, LJ75, LJ98, LJ102, LJ104, and LJ150, each in
`recommended` and `derived`, seals
`results/lj/<system>/<preset>/seed-<seed>/` and is absent. LJ150's search
budget is still unset.

## GMIN competitor rows

The recorded command is `python gmin_run_one.py {tag} {n} {index} {budget} {datafile} {coordspec}`
with `OMP_NUM_THREADS=1` and the wrapper's binary path
`/tmp/gmin-2014/wales/GMIN/bin/GMIN`. That binary is not in this tree and is
not launched. `competitor_cell` for gmin, csa, bcga, deaven_ho, pt, pa, and
minima_hopping on LJ38 and LJ75 stays absent
(`results/competitors/<method>/<system>/seed-<seed>/`).

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| v4 LJ38 CSM | `repro_campaign_execution` `lj-v4/v4_gmin_lj38_csm` | `results/campaigns/lj-v4/v4_gmin_lj38_csm/` | reproduced |
| v4 LJ38 core orbits | `repro_campaign_execution` `lj-v4/v4_gmin_lj38_sym` | `results/campaigns/lj-v4/v4_gmin_lj38_sym/` | reproduced |
| v4 LJ75 core orbits | `repro_campaign_execution` `lj-v4/v4_gmin_lj75_sym` | `results/campaigns/lj-v4/v4_gmin_lj75_sym/` | reproduced |
| v4 LJ98 core orbits | `repro_campaign_execution` `lj-v4/v4_gmin_lj98_sym` | `results/campaigns/lj-v4/v4_gmin_lj98_sym/` | reproduced |
| v4 LJ150 core orbits | `repro_campaign_execution` `lj-v4/v4_gmin_lj150_sym` | `results/campaigns/lj-v4/v4_gmin_lj150_sym/` | reproduced |
| v4 wrapper, data files, and CHAIN | `repro_campaign_execution` `lj-v4/v4_gmin_sources` | `results/campaigns/lj-v4/v4_gmin_sources/` | cli_recorded |
| v5 wrapper and data files | `repro_campaign_execution` `lj-v5/v5_gmin_wrapper` | `results/campaigns/lj-v5/v5_gmin_wrapper/` | cli_recorded |
| v5 GMIN result rows | none | none | absent |

## GOFEE equal-wall table

`gofee_summary` seals `results/gofee/summary/`. The competitor medians are
verified-from-handoff. The GOFEE method rows are absent. `gofee_cell` seals
`results/gofee/<system>/seed-<seed>/` and is absent.

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| LJ38 GMIN median energy and wall | `gofee_summary` | `results/gofee/summary/` | verified-from-handoff |
| LJ75 GMIN median energy and wall | `gofee_summary` | `results/gofee/summary/` | verified-from-handoff |
| LJ38 GOFEE | `gofee_cell` | `results/gofee/lj38/seed-<seed>/` | absent |
| LJ75 GOFEE | `gofee_cell` | `results/gofee/lj75/seed-<seed>/` | absent |

## Entropy-temperature table and figure

`entropy_summary` seals `results/entropy/summary/` with status
`committed_aggregate` and `per_seed_csv: reproduced`. The per-seed campaign
recomputed hits and PAR-2 for all 16 CSVs against `summary.json`. The
entropy handoff `SHA256SUMS` lists bundles only. `entropy_cell` is the
unlaunched search and stays absent (`results/entropy/<system>/<preset>/<arm>/seed-<seed>/`).

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| LJ38 recommended fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ38 recommended entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ38 derived fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ38 derived entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ55 recommended fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ55 recommended entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ55 derived fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ55 derived entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ75 recommended fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ75 recommended entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ75 derived fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ75 derived entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ98 recommended fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ98 recommended entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ98 derived fixed | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| LJ98 derived entropy | `repro_campaign_execution` `entropy-T-v2/per_seed` | `results/campaigns/entropy-T-v2/per_seed/` | reproduced |
| Figure `entropy_par2.svg` | `paper_tables` | `results/paper/` | reproduced |

## Other search cells

All of these exit closed. `family_status` seals `results/status/` with
`not_run`.

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| Morse rho 6, 10, 14 at N 38, 55, 75 | `morse_cell` | `results/morse/rho-<rho>/n<size>/seed-<seed>/` | absent |
| Metals Si Stillinger-Weber, Si Tersoff, Pt Sutton-Chen, Au Sutton-Chen | `metal_cell` | `results/metals/<system>/seed-<seed>/` | absent |
| Surfaces CuH2 slab, CuH2 FCC slab, CuH2 tiny, Au(gxy), Au(gxy) A408 | `surface_cell` | `results/surfaces/<slab>/<adsorbate>/seed-<seed>/` | absent |
| Molecular H2O2, H2O4, H2O6, anneal and CREST | `water_anneal`, `water_crest` | `results/molecular/<system>/<kind>/ensemble-<index>/` | absent |
| Ablation `CATALOG_HISTO_SCREEN` on and off, LJ75 | `ablation` | `results/ablation/CATALOG_HISTO_SCREEN/lj75/<arm>/index-<index>/` | absent |
| Ensemble shared and control for LJ75, LJ98, LJ102, LJ104 | `lj_ensemble` | `results/ensemble/<system>/<arm>/index-<index>/` | absent |
| Occupancy LJ75 and LJ98 | `occupancy_ensemble` | `results/occupancy/<system>/index-<index>/` | absent |
| Occupancy LJ38 | `family_status` | `results/status/` | absent (`calibration_absent`; no calibration JSON) |

## CUTEst and SOTA figures

The rules exist. Smoke does not execute them, and this port has not produced
their seals.

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| CUTEst performance, data, and Pareto figures | `cutest_figures` | `results/figures/cutest_performance_profile.png`, `cutest_data_profile.png`, `cutest_pareto.png` | absent |
| CUTEst summary | `cutest_summary` | `results/cutest_summary.csv` | absent |
| SOTA table (csv, org, tex) and summary | `sota_table`, `sota_summary` | `results/sota_table.csv`, `results/sota_summary.txt` | absent |
