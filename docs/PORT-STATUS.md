# Port status

Knowledge base `docs/snakemake-kb` at `0be756ee`, on main `89552d8d`, and on
`origin/docs/snakemake-kb`. A paper number in this file is
`produced-by-rule`, `verified-from-handoff`, or `absent`.

`produced-by-rule` means this tree launched the command and sealed the
parsed result. `verified-from-handoff` means a committed file's digest
matched and the search was not launched again. Campaign seals that recompute
a CSV still store status `reproduced` internally. That word is a CSV check,
and the paper label for it is `verified-from-handoff`. `absent` means the
run or the paper quantity is not in this tree. `repro_inputs_ready` stays
false. A dry-run is not a measurement.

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
commit, applies `resources/patches/lj_cluster_search_derived.patch`, and
builds `lj_cluster_search` with `--features bank-rpc`.

The unpatched example of that commit is sha256
`a75cc25553b01adf5c241d11b150eceafdc3036d50772d9656a7063b16c162da`.
Its allowlist accepts `rec` and has no `derived` token. `recommended` is
not in the allowlist and panics. Tokens that turn on `budget_window` and
`bayes_screen` leave `bayes_threshold` at 0.05, and the later unconditional
assignments clear those two flags. `Config::derived` is recommended plus
`budget_window`, `bayes_screen`, and
`bayes_threshold = (R-S)/(2R-S) = 7/15` for screen 25 and relax 200.

The patched binary is sha256
`bcf3eee232de1be48a3bbab907f42f6cc2e0822295867741f8a313c2b396bc30`.
`lj_cell` calls that binary for both presets. `recommended` maps to argv
token `rec`. `derived` maps to token `derived`, and the patch restores
`budget_window`, `bayes_screen`, and `bayes_threshold` after the
`RELAX_STEPS` override. Recommended seed 2000 stdout matches the unpatched
binary. The vendored snapshot pin stays
`4e11d29b375fb31bbd50f9c396e9e3124e6075b2`. `hw.json` `anneal_commit` is
that package pin. The measurement identity is `status.json` `binary_sha256`.

The thin `anneal-3381f576.bundle` is not a build source. It remains in the
water-v7 handoff because `SHA256SUMS` lists it. Parent `33d553a5` is not
required.

`anneal/scripts/elja_jcc_lj_ensemble.sh` no longer falls back to `$HOME`.
The two campaign-source manifests record that edited file. The hard-LJ patch
itself is unchanged.

## How a seal names the machine

Every seal's `hw.json` sets `machine` to `not paper machine` and records
`cpu_model` (the model-name line) and `cpu_model_id` (the numeric `model`
line). This host's model-name line is generic and its numeric model is 173.
That is not a claim that the host is the paper machine. GOFEE, entropy, and
LJ150 campaign rows are family 6 model 207. Those rows stay labeled 207 and
are not mixed into a model 173 measurement.

## Recorded inputs

`paper-input-stubs` tip `97eec31da28372b5a8ff4029f32a9f5e27c6dc8c` on base
`89552d8dc4d4ff6fd4a01309c5491ff4dda69630` names five rules and exits 2.
Those names are implemented in `workflow/rules/paper_inputs.smk` and included
from `workflow/Snakefile`. The bundle is not vendored. `equal_wall.py` is
not vendored: the campaign script embeds a workspace path and a store path.

| Cell | Rule | Seal | Status |
| --- | --- | --- | --- |
| Entropy-T v1 and v2 per-seed CSVs | `entropy_t_per_seed` | `results/inputs/entropy-t/` | verified-from-handoff |
| Reference minima (SW, Tersoff, Sutton-Chen) | `reference_minima` | `results/inputs/reference-minima/` | verified-from-handoff |
| LJ38 census radius | `lj_occupancy_calibration` | `results/calibration/lj38-seal/` | produced-by-rule |
| LJ150 wall cap | `lj150_budget` | `results/inputs/lj150-budget/` | absent |
| GOFEE equal-wall cost shares | `gofee_equal_wall_cost_shares` | `results/inputs/gofee-equal-wall/` | absent |

Entropy v2 tip `28dba7d87c4ce239644dbbffcbbe8f81c4f9aeb6`, stream `77c4f216`,
requires `afe32030`. Its binary sha256
`3975a57cda67847105a523b7592fa0452dfd7d7048d92d03b80ec811aa456647` is not in
the handoff. Entropy v1 tip `971589eb25db0715047cf22673a783ee7b3a7625`,
stream `5d59155e`, binary sha256
`e9a8c9eedd0046f71d721340057b63508f71024fb7ac92a4055a117d548395bd`, is not
present either. The recorded command is
`ljrunner N SEED BUDGET REFERENCE 0.0001 PRESET ARM`. The seal checked 1728
rows. The searches were not rerun. Both campaigns are CPU model 207.

`lj_occupancy_calibration` runs
`lj_census_calibration 38 200 3800000 0.01` from the deposited binary
sha256 `eaf025d6e81d1076fd65a1ab155911007d599ab67c3716b12181e79cac073541`
with `libira.so` sha256
`c823944120a7d2cc536a23982fbefb7f75c6adef6d5689944405e1275453e583`
(IRA upstream `4bb1319042d22181a7d86e342f809c055122865f`). The command does
not read `lj38.points`. The regenerated radius is
`6.29391953012823502e-5`, with 200 of 248 pairs accepted. That JSON is
`results/calibration/lj38.json` and is an `ancient()` input of
`occupancy_ensemble` for LJ38. The occupancy ensemble budget for LJ38 is 0,
so the ensemble stays fail-closed.

LJ150 copied rows use force-call budget 4000000, seeds 2000-2015, reference
`-893.310258`, tolerance 0.001. `wall_seconds` is elapsed time. The 50900s
figure in another record is not this cap. The cell is not launched. CPU
model 207.

GOFEE has no `gofee.csv`, no anneal rows, and no `gp_fit_s`, `relax_s`,
`potential_s`, or `other_s`. No wall cap was formed. Partial medians are
not the cap. LJ38 GMIN in that CSV is 100 rows, 98 successes, median wall
20.690307985 s. LJ75 is 172 of 200 rows, 0 successes, median wall
86.791086985 s. One CPU model, 207. `gofee_cell` stays fail-closed.

## LJ search cells

`lj_cell` launches the patched example for LJ38 (budget 400000, seeds
2000-2071), LJ55 (1000000, 2000-2047), LJ75 (4000000, 2000-2199), and LJ98
(4000000, 2000-2047), presets `recommended` and `derived`. The hit rule in
the seal is best energy `<=` reference `+ 0.001`, recomputed from the
printed 6-decimal best. The binary's own solved flag is not the paper hit.
`lj_cluster_search` charges the full budget. v5 `force_count` is the
early-stop ledger from `lj_gate`, so call counts differ when the energies
agree. LJ13, LJ102, and LJ104 stay outside this matrix.

All 736 `lj_cell` seals are `produced-by-rule`. Each `status.json` records binary
sha256 `bcf3eee232de1be48a3bbab907f42f6cc2e0822295867741f8a313c2b396bc30`.
Each `hw.json` says `not paper machine` and CPU model id 173.

| System | Preset | N | Rule hits | v5 hits | Energy mismatches | Call mismatches | Hit mismatches |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LJ38 | recommended | 72 | 72 | 72 | 72 | 72 | 0 |
| LJ38 | derived | 72 | 72 | 72 | 72 | 72 | 0 |
| LJ55 | recommended | 48 | 48 | 48 | 48 | 48 | 0 |
| LJ55 | derived | 48 | 48 | 48 | 48 | 48 | 0 |
| LJ75 | recommended | 200 | 198 | 200 | 200 | 200 | 2 |
| LJ75 | derived | 200 | 200 | 200 | 200 | 200 | 0 |
| LJ98 | recommended | 48 | 30 | 48 | 19 | 48 | 18 |
| LJ98 | derived | 48 | 39 | 46 | 12 | 46 | 11 |

Across the 736 rows: 671 energy mismatches, 734 call mismatches, 31 hit
mismatches. `resources/lj-produced/board.json` lists every seed. The example
charges the full budget, so the charged call count is the budget on these
rows and v5 `force_count` is the early-stop ledger. The two rows whose call
counts match are LJ98 derived seeds 2028 and 2047. Both spent 4000000 calls.
Seed 2028 is a rule hit (`-543.665361`) and a v5 miss (`-542.204764`). Seed
2047 is a rule hit (`-543.665361`) and a v5 miss (`-541.894959`).

On LJ38, LJ55, and LJ75 the example's printed best is the deposited
minimum whenever the seed hits, and v5 stopped at the first energy inside
the 0.001 window. LJ38 recommended seed 2000 is the pattern: rule best
`-173.928427`, calls 400000, calls to the printed crossing 609; v5 best
`-173.927711`, force_count 478, force_to_hit 478; both hit. The two LJ75
recommended hit mismatches are seeds 2030 and 2121. The rule best is
`-396.282249` (miss). v5 hit inside the window (`-397.491516` and
`-397.491687`).

LJ98 recommended misses 18 seeds that v5 hit: 2000, 2002, 2003, 2007, 2012,
2013, 2015, 2017, 2020, 2023, 2027, 2028, 2031, 2035, 2038, 2041, 2042, 2043.
LJ98 derived misses 9 seeds that v5 hit: 2008, 2009, 2012, 2018, 2021, 2025,
2033, 2037, 2046. The rule hit on derived seeds 2028 and 2047 is the other
direction, above. `calls_to_hit` is set only when the example prints a
crossed line. 472 hits have no such line, so that field is null there.

`paper_tables` reads `resources/lj-produced/board.json`, which
`workflow/scripts/compare_lj_v5.py` writes from the seals. Smoke does not
schedule the 736 searches.

## Water table

`paper_tables` writes `results/paper/water.csv` from the sealed bootstrap.
The paired median (anneal minus CREST) is `-0.2252945` s. The campaign seal
status is `reproduced` with `launched` false. The paper label is
`verified-from-handoff`.

`water_anneal` and `water_crest` were not run. conda-forge linux-64 tblite
0.7.0 `libtblite.so.0.7.0` is 2728688 bytes, sha256
`5f46cbe0364f5a7d0f381713df03861b06d5d84b0fa63c57be029aab94361725`. The
scored library is 7588192 bytes, sha256
`75ae1d12707103da5f4af620156435fbd7c0b0adb105bab29d156e13ab9b6845` (commit
`fa8a4416`). conda-forge CREST 3.0.2 `bin/crest` is 28173672 bytes, sha256
`66d3faee7167569a163ef0a86559e52bb0682addd496c3048161c131f83f4814`
(`hc15f34f_0`), and 28491864 bytes, sha256
`16c5de4578000dfd8ea5758da9f5c497778be0dd7a6a1c1e8933030479d0e56e`
(`h8876d29_1`). The scored stub is 109464 bytes, sha256
`40713e2d961d13fd58a23bb5995f3677b4c274f51ce6860ab38ddf730198121f` (commit
`af7eb992`). `libcrest.so` sha256
`0781808e15a83a8a3495ad870652e4ac91f9879ae4b99edde2dc0ce001994366` and
`libxtb_engine.so` sha256
`750f755b32fc73f37c0eaff5fa6b1f7aea69b330893f5b93ebf7910a2b70fd63` are not
in those packages. `water_hexamer` was not built. The scored binary in the
handoff is 7344648 bytes, sha256
`963822955120cdf10df179450d4f79cbcb7d33319a02625a9663c1d1412fdb88`.

| Cell | Rule | Status |
| --- | --- | --- |
| Paired median (anneal minus CREST) | `paper_tables` from `water_v7_bootstrap` | verified-from-handoff |
| Figure `water_gap.svg` | `paper_tables` | verified-from-handoff |
| Windows 1, 2, and 3 | `repro_campaign_execution` | verified-from-handoff |
| v4 and v5 anneal and CREST rows | `repro_campaign_execution` | absent |
| `water_anneal` and `water_crest` for H2O6 | `water_anneal`, `water_crest` | absent |

## GMIN competitor rows

The Wales tarball `https://www-wales.ch.cam.ac.uk/svn.tar.bz2` is 122734880
bytes and matches sha256
`e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd`. This
image has no `gfortran`, so the wrapper's GMIN binary was not
built. The wrapper requires a `{coordspec}` and the handoff has no coords
file. `competitor_cell` stays fail-closed. No GMIN energy was invented.

v4 GMIN CSVs that match their declared sha256 stay `verified-from-handoff`
under `repro_campaign_execution`. The v4 and v5 wrapper seals are command
ledgers (`cli_recorded` inside the campaign seal) and are not
`produced-by-rule`. v5 has no GMIN result CSV.

## Metals and the other closed families

`reference_minima` records the measured energies, and `metal_cell` stays
fail-closed because its search binary is empty.

| System | Energy | Reference file |
| --- | --- | --- |
| Si Stillinger-Weber, n=8 | -34.675827134138608 | `structures/sw/si-sw-diamond-8.xyz` |
| Si Tersoff, n=8 | -37.036760101644866 | `structures/tersoff/si-diamond-8.xyz` |
| Pt Sutton-Chen, n=38 | -200.65532816259454 | `structures/sutton-chen/pt38-sc.xyz` |
| Au Sutton-Chen, n=38 | -129.42992049533953 | `structures/sutton-chen/au38-sc.xyz` |

The reference seal also records Pt75 `-405.21486898438894`, Au75
`-261.37819890673518`, and carbon Tersoff `-58.964113677955524`. Carbon is
not a second config system. Binary sha256 values are SW
`1af2584e2faffce5519f294d18897a8ad94324b8fecd9aae319a63b99b55db83`, Tersoff
`c837b01554162d0ae94f12458e1da2c6186f6b4e5a00b79f2669dcdeac9fa7b7`, and
Sutton-Chen
`bc0ee352e7a47ac5da56e1a22bb9da91f346417b2459722289a6a0f1f87e7818`.

Morse, surfaces, ablation, the LJ ensemble, and the occupancy ensemble are
`absent`. LJ75 and LJ98 occupancy calibrations remain the handed-off
`results_jcc/calibration` files and were not regenerated.

## Library boards from handed-off CSVs

v4 and v5 LJ boards, and the entropy per-seed campaign under
`resources/campaigns/entropy-T-v2`, recompute hits and PAR-2 from committed
CSVs. Their paper label is `verified-from-handoff`. They are not the
`lj_cell` rows above.

## CUTEst and SOTA figures

`cutest_figures`, `cutest_summary`, `sota_table`, and `sota_summary` exist.
Smoke does not execute them. Their seals are `absent`.
