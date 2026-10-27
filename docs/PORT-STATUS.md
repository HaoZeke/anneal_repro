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

The LJ pin is the `commit` field of `anneal/.gitrepo` and is not restated
in a YAML file. That commit is
`36086e988c5a71c156ffcbde152bf321a6f5ef25` on `fix/lj-csm-move`. Its tree
is the audited `da7f942298a666843fa61118fef786a0e2b73b4c`. `common.smk` and
`validate_config` inject `anneal_commit` and `anneal_source_commit` from
that file before schema validation. A new seal records
`anneal_pin_source=anneal/.gitrepo`. The historical
`results_lj_csm/*/PROVENANCE` files still say `anneal_commit=da7f9422`.

`lj_cell` builds `lj_board` from that tree. The binary calls
`cluster_search::search` with `Config::derived` or `Config::recommended`
and `Ledger::stop_below(reference + 0.001)`. `calls` and `calls_to_hit`
are the force-call count at the first crossing. A miss leaves that field
empty and PAR-2 charges twice the budget. The measurement identity is
`status.json` `binary_sha256`.

`lj_occupancy_calibration` still runs the deposited `3381f576` census
binary. It is not retargeted to `36086e98`. `water_hexamer` is built from
the workspace pin `36086e98` plus `water-36086.patch`. The scored water
example was `3381f576`. The thin `anneal-3381f576.bundle` is not a build
source. `fetch_anneal_source.py` refuses a URL that names it.

`anneal/scripts/elja_jcc_lj_ensemble.sh` no longer falls back to `$HOME`.
The frozen molslab manifests still record the `4e11d29` copy of that
script. The live script is not that file.

## How a seal names the machine

`config/config.yaml` `paper_machine` declares vendor `GenuineIntel`,
family 6, model 173, stepping 1, and 8 cores. `memory_kib` is null: the
paper-machine notes record the CPU and do not record memory. A seal is
`paper machine` when every non-null field matches the host. A null memory
field is not a mismatch. The reason lists the fields that matched and
says that memory was not declared. A differed field, including model 207,
is `not paper machine` and the reason names that field. GOFEE, entropy,
and LJ150 campaign rows stay the recorded model 207 rows. They are not
relabeled.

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

`lj_cell` runs `lj_board` for LJ38 (budget 400000, seeds 2000-2071), LJ55
(1000000, 2000-2047), LJ75 (4000000, 2000-2199), and LJ98 (4000000,
2000-2047), presets `recommended` and `derived`. `calls` and
`calls_to_hit` are the force-call count at the first crossing. A miss
charges twice the budget in PAR-2. The comparison is
`workflow/scripts/compare_lj_audit.py` against `results_lj_csm` and the
reference rows, with each recorded scientific mismatch applied. It is not a
comparison to the v5 CSVs.

All 736 seals are `produced-by-rule`. The binary sha256 is
`ebefa9557ae57fd7d898842fa05af7503e204c34555a6935bf04073412ab3d05`.
`compare_lj_audit.py` reports no seed mismatch. `resources/lj-produced/board.json`
records that, with `bugs` empty and `anneal_pin_source=anneal/.gitrepo`.

| System | Preset | Seeds | Audit hits | Rule hits | Audit call PAR-2 | Rule call PAR-2 |
| --- | --- | --- | --- | --- | --- | --- |
| LJ38 | recommended | 72 | 72 | 72 | 805.5972222222222 | 805.5972222222222 |
| LJ38 | derived | 72 | 72 | 72 | 813.375 | 813.375 |
| LJ55 | recommended | 48 | 48 | 48 | 17128.583333333332 | 17128.583333333332 |
| LJ55 | derived | 48 | 48 | 48 | 25385.270833333332 | 25385.270833333332 |
| LJ75 | recommended | 200 | 200 | 200 | 32363.98 | 32363.98 |
| LJ75 | derived | 200 | 200 | 200 | 27107.045 | 27107.045 |
| LJ98 | recommended | 48 | 47 | 47 | 928259.9583333334 | 928259.9583333334 |
| LJ98 | derived | 48 | 47 | 47 | 1313909.1041666667 | 1313909.1041666667 |

This host's seals say `paper machine`. The reason is `matched vendor, family, model, stepping, cores; memory_kib is not declared for the paper machine (host 49342768)`. Smoke does not schedule the 736 searches.

## LJ trace and entropy temperature

`lj_trace` and `entropy_t` build `lj_trace` and `ljrunner` from the vendored
pin plus `workflow/anneal_trace/trace-entropy.patch`. The vendored tree is
not edited, so `lj_cell` still builds the unpatched `lj_board`. The anneal
commits are a thin bundle that requires the pin. Smoke does not launch
either grid: `paper_tables` reads the seals only when `campaign_smoke` is
false. `entropy_t` uses 48 LJ75 seeds (2000-2047), not the 200-seed
`lj_cell` matrix. The tolerance is 1e-4 and the ledger is not stopped
early. `lj_trace` is LJ38 seed 2000, both presets, budget 400000, stopped
at the deposited minimum plus 0.001. The anneal bundle requires
`36086e988c5a71c156ffcbde152bf321a6f5ef25` and its head is
`a10c44018a64494f389267ebc4419f361dac970f`. `ljrunner` sha256 is
`b76ae2e70931c362fdf50bbe42455e04dfd1a0bf5729270044cb80ceff5bc0f4`.

Traced and quiet runs of that binary share the best energy and the calls
to the hit. Both presets: `best_bits` `c065bdafcfbc75a8`, best
`-173.9277113610126`, `calls_to_hit` 478, charged 478. The sealed CSV has
two rows, a `temperature_update` at 390 calls and the stopping `accept` at
478. Recommended temperature is 0.8. Derived temperature is
`4.385964912280702e-15`. The unpatched `lj_board` seals for the same two
seeds also record `calls_to_hit` 478 and best `-173.927711`.

`entropy_t` sealed 864 seeds. Reference v2 is tip `28dba7d8` on stream
`77c4f216`, requiring `afe32030`, rustc 1.88.0, `RUSTFLAGS` unset, and
the five single-thread variables. This rule is `36086e98` plus the trace
patch, the same rustc and the same five variables. No `ENTROPY_T` or
occupancy variable exists in the hop, and none is set. Budget, reference,
tolerance, and the preset constructors match: `Config::recommended` or
`Config::derived`, then `occupancy_temperature` from the arm. Charged
calls match the reference run on every seed.

The resolved JSON is `anneal-cluster-config-v1`, 137 fields. For every
system, preset, and arm, setting `continuous_symmetry` to `Off` on this
commit reproduces the reference run's digest. The rule's value is
`{"group":"measure","interval":10,"reseed_hops":5}`. The reference run's value is
`{"group":"off"}`. That is the only field that differs. `36086e98` sets
it in `recommended` and `communicating`, which `derived` inherits. The
audited `lj_board` binary is that commit, so the rule matches the paper.
The reference run matches the older default. The digest gap is that commit, not a
mis-resolved preset, and the diagnostic no longer counts it as a bug.

`Measure` projects onto `C_i`, `C_5`, and `D_5h` every 10 quenches and,
on an icosahedral plateau, reseeds after 5 hops without a new incumbent.
The reseed draws from the search RNG. Every seed therefore finishes the
budget on a different hop count. LJ38 seed 2000, recommended, still hits
at 248 calls on both sides. The hop totals are 4715 here and 6383 (fixed)
or 6113 (entropy) on the reference run, because the symmetry move keeps running
after the hit. Hop count is not counted as a bug in the rule.

The remaining comparison is 1008 outcome fields: `force_to_hit` on 658
seeds, `best` on 271, and `hit` on 79. Those are the symmetry move
changing the chain, recorded against the reference run and not a second preset.

| system | preset | arm | rule hits | Reference hits | rule PAR-2 | Reference PAR-2 | outcome fields |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| LJ38 | recommended | fixed | 72/72 | 72/72 | 1615.902778 | 1514.78 | 22 |
| LJ38 | recommended | entropy | 72/72 | 72/72 | 1615.902778 | 1514.78 | 22 |
| LJ38 | derived | fixed | 72/72 | 72/72 | 1722.166667 | 1661.42 | 25 |
| LJ38 | derived | entropy | 72/72 | 72/72 | 1533.138889 | 1479.79 | 23 |
| LJ55 | recommended | fixed | 48/48 | 48/48 | 21650.791667 | 25651.54 | 51 |
| LJ55 | recommended | entropy | 48/48 | 48/48 | 21650.791667 | 24189.31 | 51 |
| LJ55 | derived | fixed | 48/48 | 48/48 | 35480.416667 | 37398.85 | 50 |
| LJ55 | derived | entropy | 48/48 | 48/48 | 47680.083333 | 47931.77 | 53 |
| LJ75 | recommended | fixed | 43/48 | 39/48 | 2011196.770833 | 3158341.00 | 100 |
| LJ75 | recommended | entropy | 44/48 | 40/48 | 1916205.229167 | 3019679.85 | 101 |
| LJ75 | derived | fixed | 40/48 | 44/48 | 2654280.250000 | 2141186.81 | 97 |
| LJ75 | derived | entropy | 43/48 | 41/48 | 2241069.291667 | 2600113.27 | 105 |
| LJ98 | recommended | fixed | 43/48 | 45/48 | 1913765.958333 | 1898441.25 | 77 |
| LJ98 | recommended | entropy | 43/48 | 45/48 | 1882446.541667 | 1898441.25 | 77 |
| LJ98 | derived | fixed | 42/48 | 44/48 | 2483778.291667 | 1694186.21 | 72 |
| LJ98 | derived | entropy | 39/48 | 46/48 | 2986125.416667 | 1564436.33 | 82 |

Hit bugs, reference then rule: LJ75 derived entropy 2002 F/T, 2003 T/F,
2004 F/T, 2008 T/F, 2011 T/F, 2015 F/T, 2027 F/T, 2028 F/T, 2030 F/T,
2034 T/F, 2039 F/T, 2042 T/F. LJ75 derived fixed 2006 T/F, 2013 T/F,
2015 T/F, 2019 F/T, 2028 F/T, 2032 T/F, 2033 T/F, 2047 T/F. LJ75
recommended entropy 2001 F/T, 2004 F/T, 2009 T/F, 2011 T/F, 2015 F/T,
2023 F/T, 2027 T/F, 2028 T/F, 2030 F/T, 2036 F/T, 2038 F/T, 2040 F/T.
LJ75 recommended fixed 2001 F/T, 2004 F/T, 2009 T/F, 2011 T/F, 2013 F/T,
2015 F/T, 2023 F/T, 2027 T/F, 2028 T/F, 2030 F/T, 2036 F/T, 2040 F/T.
LJ98 derived entropy 2001 T/F, 2002 T/F, 2006 T/F, 2010 F/T, 2016 F/T,
2024 T/F, 2033 T/F, 2037 T/F, 2039 T/F, 2041 T/F, 2046 T/F. LJ98 derived
fixed 2011 F/T, 2020 F/T, 2021 T/F, 2025 T/F, 2029 T/F, 2041 T/F, 2044
T/F, 2047 F/T. LJ98 recommended entropy 2010 F/T, 2014 F/T, 2018 T/F,
2019 F/T, 2024 T/F, 2032 T/F, 2038 T/F, 2046 T/F. LJ98 recommended fixed
2010 F/T, 2014 F/T, 2018 T/F, 2019 F/T, 2024 T/F, 2032 T/F, 2038 T/F,
2046 T/F. LJ38 and LJ55 have no hit bugs.

The derived temperature `4.385964912280702e-15` on the LJ38 seed 2000
trace is the budget-window design point at a zero gap.
`BudgetWindowTemperature` uses `d = 3N = 114` and `theta = 0.5`, and the
gap is at least `1e-12`, so `T = 0.5 * 1e-12 / 114`. The chain is standing
on its incumbent, before any rejection. Both presets stop on that seed's
first FCC quench, at 478 calls, so the temperature is recorded and then
never used. The audited `lj_board` seals agree: 38 of 72 LJ38 seeds share
a hit clock across the two presets, and 34 do not (seed 2007 is 1121
recommended calls and 1909 derived calls). Derived is not a pure quench
on the campaign. The value matches the formula. It is not a bug.

The `7.97050884356756e10` maximum is LJ38 derived entropy seed 2053.
`raised` is 0, so the occupancy deficit did not produce it. The same
seed's fixed arm tops out at 24.3. The huge value is the budget-window
escape floor `b / ln(B + e)` after the entropy arm's trajectory split.
`occupancy_temperature` returns 0 when the base is not finite and
positive (`src/catalog/occupancy.rs`). A non-finite base on the fixed arm
is skipped by the trajectory summary; on the entropy arm it is stored as
0 and the Metropolis step changes. 188 entropy seeds have `temp_min` 0
and no fixed seed does. That return is a bug: the law's result is not
allowed to fall below the base. The sealed grid still contains it.
`entropy_t_per_seed` remains `verified-from-handoff`.

## Water table

`paper_tables` writes `results/paper/water.csv` from the sealed bootstrap.
The paired median (anneal minus CREST) is `-0.2252945` s. The campaign seal
status is `reproduced` with `launched` false. The paper label for that
bootstrap is `verified-from-handoff`.

The scored `bin/crest` in h2h-water-v7 is a 109464-byte dynamically linked
meson stub, sha256
`40713e2d961d13fd58a23bb5995f3677b4c274f51ce6860ab38ddf730198121f`.
`libcrest.so` holds the program (sha256
`0781808e15a83a8a3495ad870652e4ac91f9879ae4b99edde2dc0ce001994366`).
The scored `libtblite` is a source build of tblite `fa8a4416` (tag
`v0.7.0`), 7588192 bytes, sha256
`75ae1d12707103da5f4af620156435fbd7c0b0adb105bab29d156e13ab9b6845`.
CREST is commit `af7eb992`. The scored `libxtb_engine.so` is 26488 bytes,
sha256
`750f755b32fc73f37c0eaff5fa6b1f7aea69b330893f5b93ebf7910a2b70fd63`.
The scored water `libira.so` is commit `82f278c6` on base `4bb13190`,
162208 bytes, sha256
`2924205efff3133bb28e44e682740597916a371b0c1982da44aef024352bc929`.
The scored `water_hexamer` is 7344648 bytes, sha256
`963822955120cdf10df179450d4f79cbcb7d33319a02625a9663c1d1412fdb88`,
built from anneal `3381f576` with rustc 1.99.1.

`build_water_env` builds that stack from those commits. The bytes do not
match the scored files. This image has conda-forge gfortran
`GNU Fortran (conda-forge gcc 14.3.0-20) 14.3.0` and rustc 1.88.0. The
scored host used gfortran 13.3.0 and rustc 1.99.1. CREST's toml-f wrap
tracks `head`; the build checks out tblite's toml-f
`51a26158c6d52bbc59cb482bdd13f00d7fd032a3` so the modules agree. The scored `water.xyz` (`e03358dd`, 563 bytes) is not in the v7 handoff,
not in the v8-v12 handoffs, and not in the v10-v12 window archives. Every
recovered file with the comment `water hexamer rough start, angstrom` is
`workflow/molecular/water-v10.xyz`, also 563 bytes, sha256
`faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a`.
`e03358dd` cannot be recovered. Both arms of the new windows use
`faaba243`. Anneal reads it as absolute coordinates through
`WATER_START_XYZ` (`workflow/molecular/water-36086.patch` on the workspace
pin `36086e98`). CREST copies the same file to `water.xyz`. The result is
a new environment. It is not `verified-from-handoff`.

| Artifact | Built bytes | Built sha256 |
| --- | --- | --- |
| `bin/crest` | 110664 | `57857d81dd5bc363081c285d756b18aad02679abce52ae797a38069ab774324b` |
| `libcrest.so` | 22592072 | `37a8e98745f666ac7a513e4cae3a78f22c00d059ad14bb61c717317f22823ae8` |
| `libtblite.so.0.7.0` | 10928312 | `4dd0beb53f86a0a00e9e99ef352ce9a0651e3da32999a6de98ae8e84040e0879` |
| `libxtb_engine.so` | 26744 | `f3cea9063a2420b30e844ae50cec4b5c4bd23ee34ad618c209e0056ef1097ad9` |
| `libira.so` | 347912 | `35d5fa1240790f62887b2c823fcdf4ff49318885f23dae433273d236876a607d` |
| `water_hexamer` | 6541864 | `1c9c975172d057ca390d471a661034023601f868c87895ae987449b964a18b03` |

The isomer files are GFN2-xTB relaxations, on this tblite, of the Prism,
Cage, Book, and Cyclic Cartesian coordinates in the ESI of Malloum,
Fifen, Dhaouadi, Nana Engo and Conradie, *New J. Chem.* **2019**, *43*,
13020 (DOI 10.1039/C9NJ01659G). Atom order is O, H, H. L-BFGS-B stopped
at a maximum Cartesian gradient below `1e-7` Hartree/Å. The energies are
prism `-30.4965068813` Eh, cage `-30.4963532804`, book `-30.4939275286`,
and cyclic-chair `-30.4903856105`. The v7 reference energies are
`-30.4965068660`, `-30.4963532466`, `-30.4939273972`, and
`-30.4903855812`. The binary prints `isomer_gate_A` `0.784112`. That
value moved from the scored `0.784715` because it is half the minimum
inter-reference IRA RMSD of these GFN2 relaxations on this tblite. Both
arms use `0.784112`.

`water_hexamer` is built from `36086e98`. `876a2d92` does not apply on
that tree: its parent is `2f7f3d51` on the `3381f576` line, and the
answer-polish functions are not in `36086e98`. `water-36086.patch` ports
the driver behavior. `WATER_POLISH_EXTERNAL` unset leaves the search
alone. Set to `1`, a geometry already inside the gate is left alone, and
otherwise Euclidean LBFGS stops at the first accepted iterate inside the
gate. CREST `--opt extreme` runs only if that geometry is still outside.
`crest-ancopt-format.patch` changes the ancopt and rfo progress formats
from `(1x,"("f7.2"%)")` to `(1x,"(",f7.2,"%)")`. CREST's CI at
`af7eb992` tests GNU Fortran 11 and 12 and Intel oneAPI 2023.1.0. The
comma form is the Fortran those compilers accept. gfortran 14.3 on this
host rejects the missing comma at run time. Rebuilding with gfortran 13
would keep the nonstandard format and would sit outside that CI matrix.
The meson stub is still 110664 bytes, sha256 `57857d81`. The code is
`libcrest.so`, now sha256 `37a8e987`. `water_hexamer` is unchanged,
sha256 `1c9c9751`.

`crest water.xyz -T 1` does call ancopt. The initial optimization
(`trialOPT_calculator`) and the ensemble optimization (`crest_oloop`)
both pass `pr=.false.`, so the progress format is not executed. The
initial step prints `Geometry successfully optimized.` Ensemble sorting
then reports `0 of 180 structures successfully optimized` on every one
of the 96 MD logs, before the format fix and after it. The cause is
`CREST_ENGRAD_CAP=4000`. The cap is reached during metadynamics, and
each later optimization's first energy+gradient returns iostatus 2. The
trajectory `crest_dynamics.trj` is written before that step. Hits score
those frames. The empty ensemble is the v7 cap. `--opt extreme` is the
call that aborted: `optimization.f90` sets `pr=.true.`, and the first
progress line is the bad format. On `37a8e987` that command writes
`crestopt.xyz` and exits 0. A smoke on this start took 0.777 s and 232
energy+gradient calls.

A v7 window is a time slot. Window 1 executes seeds 0-31. Windows 2 and
3 execute that same queue again: same seeds, same start `faaba243`,
same budget 4000. Anneal sets `WATER_SEED_FIRST` to the ensemble index
and seeds `StdRng` from that index. The window is not in the seed, the
start, or the budget, so the search repeats and the hit repeats. CREST's
command line has no seed. Each execution reads OS entropy, so each
window is a new MD sample. The 96 anneal rows are three looks at 32
searches. Wilson for an anneal arm uses 32. The 96-pair bootstrap is
v7's primary interval (Python `random.Random(20261026)`, one draw per
pair, 100000 replicates, Hyndman-Fan type 7) and it is three looks at
those seeds. The clustered bootstrap (`20261027`) resamples the 32 seeds
and keeps all three window differences. The per-seed-median bootstrap
(`20261028`) takes the middle of each seed's three differences. v7
published all three and decided on the primary. The paper does not.
Counting the same anneal search three times overstates both intervals.

`molecular.water_campaign` is `independent`. Default anneal and polish
(`WATER_POLISH_EXTERNAL=1`) each run seeds 0-95 once, and CREST run i
is paired with both. The start stays `faaba243`, the budget stays 4000,
the gate stays `0.784112`, the cap stays 4000, and the build stays
`water_hexamer` `1c9c9751` with `libcrest.so` `37a8e987`. All 288 seals
are `produced-by-rule` with `environment=new`. Default hits are 60/96.
Split into blocks of 32 the hits are 20, 19, and 21, so the 60 is not
three copies of one 20-hit block. Wilson 95% on 96 is
`(0.525107, 0.715274)`. The median wall is 16.0603825 s. Polish hits
are 71/96, and those blocks are 22, 22, and 27. Wilson 95% on 96 is
`(0.643789, 0.816941)`. The median wall is 16.066890 s. The binary
records the polish step as `inside` on 60 seeds, `crest+lbfgs` on 25,
and `lbfgs` on 11. CREST hits are 51/96, 18, 18, and 15 in those
blocks. Wilson 95% on 96 is `(0.432156, 0.627939)`. The median wall is
13.910194 s.

The paired wall median, default anneal minus CREST, is 2.280220 s. The
bootstrap draws one of the 96 differences per replicate,
`random.Random(20261026)`, 100000 replicates, Hyndman-Fan type 7. The
95% interval is `(1.905092, 3.041306)`. All 100000 replicate medians
are nonnegative. Polish minus CREST uses the same generator and seed,
started again on those 96 differences. The median is 2.182361 s and the
95% interval is `(1.811328, 2.702400)`. All 100000 replicate medians
are nonnegative.

The hit test pairs run i with run i. Default versus CREST is both hit
30, only anneal 30, only CREST 21, neither 15. The hit-rate difference,
anneal minus CREST, is 9/96. The exact McNemar p-value is the two-sided
binomial tail on those 51 discordant pairs at p=0.5, which is 0.262438.
Newcombe's 1998 method 10 gives the 95% interval
`(-0.050781, 0.233089)`. Polish versus CREST is both hit 34, only
polish 37, only CREST 17, neither 8. The difference is 20/96. The exact
McNemar p-value on those 54 discordant pairs is 0.00907334. The
Newcombe interval is `(0.060679, 0.344405)`. Both intervals use the
campaign Wilson z `1.959963984540054`. A positive covariance is reduced
by n/2 and then floored at 0. Phi is 0 when a marginal total is 0.
That polish comparison spends calls past 4000. The charged rerun below
is the comparison that stays inside the budget.

The search ledger is created with 4000 calls. After it is spent,
`Ledger::grant` raises the cap for Euclidean LBFGS, and
`crest --opt extreme` is a separate process whose energy+gradient calls
are absent from `force_calls`. A replay with `water_hexamer_fair`
sha256 `063433d2` reproduces each seal's force count, energy, outcome,
and hit, and reads CREST's `Total number of energy+grad calls`. Every
search spent 4000. The 60 `inside` seeds spent 0 polish calls, so their
total is 4000. The other 36 totals:

| seed | outcome | search | LBFGS | CREST | reeval | total |
| --- | --- | --- | --- | --- | --- | --- |
| 8 | crest+lbfgs | 4000 | 136 | 2 | 1 | 4139 |
| 9 | crest+lbfgs | 4000 | 151 | 2 | 1 | 4154 |
| 11 | crest+lbfgs | 4000 | 121 | 2 | 1 | 4124 |
| 14 | lbfgs | 4000 | 21 | 0 | 0 | 4021 |
| 15 | crest+lbfgs | 4000 | 142 | 2 | 1 | 4145 |
| 21 | crest+lbfgs | 4000 | 138 | 2 | 1 | 4141 |
| 22 | crest+lbfgs | 4000 | 132 | 2 | 1 | 4135 |
| 23 | crest+lbfgs | 4000 | 151 | 2 | 1 | 4154 |
| 25 | crest+lbfgs | 4000 | 151 | 2 | 1 | 4154 |
| 27 | lbfgs | 4000 | 58 | 0 | 0 | 4058 |
| 29 | crest+lbfgs | 4000 | 114 | 2 | 1 | 4117 |
| 30 | crest+lbfgs | 4000 | 134 | 2 | 1 | 4137 |
| 32 | crest+lbfgs | 4000 | 140 | 2 | 1 | 4143 |
| 33 | crest+lbfgs | 4000 | 130 | 2 | 1 | 4133 |
| 35 | crest+lbfgs | 4000 | 143 | 2 | 1 | 4146 |
| 36 | crest+lbfgs | 4000 | 173 | 2 | 1 | 4176 |
| 38 | crest+lbfgs | 4000 | 164 | 2 | 1 | 4167 |
| 40 | crest+lbfgs | 4000 | 118 | 2 | 1 | 4121 |
| 41 | crest+lbfgs | 4000 | 148 | 2 | 1 | 4151 |
| 50 | crest+lbfgs | 4000 | 155 | 2 | 1 | 4158 |
| 51 | lbfgs | 4000 | 57 | 0 | 0 | 4057 |
| 57 | crest+lbfgs | 4000 | 141 | 2 | 1 | 4144 |
| 61 | crest+lbfgs | 4000 | 132 | 2 | 1 | 4135 |
| 62 | lbfgs | 4000 | 95 | 0 | 0 | 4095 |
| 63 | lbfgs | 4000 | 40 | 0 | 0 | 4040 |
| 65 | crest+lbfgs | 4000 | 173 | 2 | 1 | 4176 |
| 67 | lbfgs | 4000 | 29 | 0 | 0 | 4029 |
| 71 | crest+lbfgs | 4000 | 157 | 2 | 1 | 4160 |
| 77 | lbfgs | 4000 | 31 | 0 | 0 | 4031 |
| 78 | lbfgs | 4000 | 83 | 0 | 0 | 4083 |
| 79 | lbfgs | 4000 | 53 | 0 | 0 | 4053 |
| 80 | crest+lbfgs | 4000 | 299 | 2 | 1 | 4302 |
| 82 | lbfgs | 4000 | 78 | 0 | 0 | 4078 |
| 88 | crest+lbfgs | 4000 | 120 | 2 | 1 | 4123 |
| 89 | lbfgs | 4000 | 45 | 0 | 0 | 4045 |
| 93 | crest+lbfgs | 4000 | 253 | 2 | 1 | 4256 |

`WATER_POLISH_WITHIN_BUDGET=1` takes `WATER_POLISH_RESERVE` from that
replay. A fresh process searches at `4000` minus the reserve, grants the
reserve back, and charges LBFGS, the parsed CREST calls, and the
reevaluation against the restored cap. The 60 inside seals are kept.
All 96 fair totals are at most 4000: 81 land on 4000 and 15 stop short
by 1 to 45 calls. Seed 89's shorter search is already inside the gate.
Fair hits are 70/96, in blocks of 32 the hits are 22, 21, and 27.
Wilson 95% on 96 is `(0.632737, 0.807962)`. Seed 62 is the hit the
shorter search loses. Against the original CREST runs the pairs are
both hit 34, only fair polish 36, only CREST 17, neither 9. The
difference is 19/96. The exact McNemar p-value on those 53 discordant
pairs is 0.0126603. Newcombe's interval is `(0.051494, 0.333440)`.

CREST's lowest-Epot frame in `crest_dynamics.trj` was sent through the
same polish with `WATER_POLISH_ONLY=1`. The paired MD remains the
4000-call trajectory. Those totals are 4000 plus the polish and run
from 4000 to 4618. Hits are 62/96, and the blocks are 22, 21, and 19.
Wilson 95% on 96 is `(0.546243, 0.734202)`. Against the recorded polish
the pairs are both hit 50, only recorded polish 21, only the polished
CREST frame 12, neither 13. The difference, recorded polish minus
polished CREST, is 9/96. The exact McNemar p-value on those 33
discordant pairs is 0.162756. Newcombe's interval is
`(-0.024242, 0.208269)`.

Seed 0 has the same anneal energy as the legacy seed 0. Seed 32 is a
different search. Anneal's wall is the binary's `wall_seconds`. CREST's
wall is the crest process only. The frame classifier is outside that
wall. Every seal records start `faaba243` and hardware
`03c00a95136bbd5214f87f60db5709519d2cd728a6cbe1e33b4c10cf5c0f12ec`.
That record is this host: Intel Xeon, family 6, model 173, stepping 1,
8 cores, KVM, OpenBLAS 0.3.26, one thread. It is not the v7 model 207
record.

`water_fair` remains the legacy check and its summary `role` is
`legacy`. The default arm is 20/32 in each window and the polish arm is
22/32. Those hit bits repeat. CREST on that check is 19, 20, and 17.
The paper sample is the independent campaign above.

On the library that aborted `--opt extreme` (`libcrest.so` `983eb3dc`),
the repeated-window default arm was 20/32 in each window, with a Wilson
interval computed on 96, `(0.525107, 0.715274)`, and median wall
15.568889 s. The polish arm was 22/32, Wilson on 96
`(0.589081, 0.771490)`, median wall 15.911088 s. CREST hits were 18,
21, and 17. The paired medians were 1.7288365 s and 2.1674405 s. Those
intervals treated the repeated anneal seeds as independent trials.

| Cell | Rule | Status |
| --- | --- | --- |
| Paired median (anneal minus CREST) | `paper_tables` from `water_v7_bootstrap` | verified-from-handoff |
| Figure `water_gap.svg` | `paper_tables` | verified-from-handoff |
| Windows 1, 2, and 3 | `repro_campaign_execution` | verified-from-handoff |
| v4 and v5 anneal and CREST rows | `repro_campaign_execution` | absent |
| `water_cell` independent, seeds 0-95, default, polish, and CREST | `water_independent` | produced-by-rule, environment=new, one shared start, gate 0.784112, libcrest `37a8e987`, Wilson on 96, exact McNemar and Newcombe method 10 on each anneal arm |
| independent polish charged against 4000, and CREST's best frame polished | `water_budget` | fair totals at most 4000, `water_hexamer_fair` `063433d2`, McNemar and Newcombe for the charged polish and for the shared post-step |
| `water_cell` for H2O6, three windows, default and polish | `water_cell`, `water_fair` | legacy check, produced-by-rule, repeated seeds 0-31 |

## GMIN competitor rows

`build_gmin` compiles the OptBench tarball `wales-27058.tar.bz2`, sha256
`144a703eef674a826191308b9f8dfda548d88fc7a50323687e7cc1f6e64bf348`, with
`GNU Fortran (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` at `-O2` and the
tarball's own BLAS. The data file is the published OptBench `SYMMETRISE`
input with `EDIFF 0.001` and `MAX_NPCALL 4000000` written twice at the
end, which is the v4 file. Coordinates `coords.1` through `coords.200`
match `lj75_clusters.tgz` byte for byte. Binary sha256
`ea3b030cb10381bb9092f1fbc6310b469ddcae982f7a9eed87380b137915fdd4`.

The earlier binary was the later Wales svn tree, sha256
`e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd`,
compiled with conda-forge gfortran 14.3.0 and OpenBLAS. On that binary,
LJ75 seed 4 took 127514 calls. The same seed with the exact v4 data file
still took 127514 calls, so the `MAX_NPCALL` placement was not the
cause. The OptBench binary takes 1197 calls on that seed, which is the
audit figure. Every one of the 200 call counts matches
`gmin-lj75-sym-starts-1-200.csv`.

`competitor_cell` ran those 200 starts again. All 200 seals are
`produced-by-rule`. Hits are 200/200. Call PAR-2 is 58029.630, the same
as `results/campaigns/lj-v4/v4_gmin_lj75_sym/summary.json`. The 80459.495
figure is the svn binary on this host. Each seal's `notes` records both
numbers. The 48-seed `paper_controls` ratio on `66f64a69` is in the
hit-scoring campaign section. 27107.045 stays the 200-seed `lj_cell` figure.

Oakley, Johnston and Wales,
*Phys. Chem. Chem. Phys.* **2013**, *15*, 3965, Table 1, uses core-orbit
`SYMMETRISE` for LJ75. `SYMMETRISECSM` is the LJ38 row, and the paper
says that projection is not competitive once the cluster is larger. The
published OptBench file is the `SYMMETRISE` line (`NEWRESTART 4`,
`TEMPERATURE 3.5`, `STEP 0.43 0.51`). `EDIFF 0.001` is the board
tolerance. The published file's `0.003` would widen the hit.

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

## Hit scoring on 66f64a69

The handoff tarball sha256 is
`9e3e56a836e4dc49f54fd227907e4b5dd99989f46ec5ed7d644fd0d3a5c2c554`.
`sha256sum -c SHA256SUMS` matches. The eleven anneal bundles fetch in
order onto `36086e988c5a71c156ffcbde152bf321a6f5ef25` and the tip is
`66f64a691a77335bc89ff20a100f3c010257855f`. Each commit has author and
committer Rohit Goswami `<rgoswami@ieee.org>`, `%G?` is `N`, `git cat-file
-p` has no `gpgsig`, and `git interpret-trailers --parse` is empty.
`36086e98` is an ancestor of the tip.

`66f64a69` is not a scoring-only change for every system. For an LJ
`recommended` or `derived` `paper_controls` run it is. Those presets leave
`Config::answer_gradient` at its default `0.0`, and `paper_controls` does
not set it. The post-search reoptimisation returns immediately unless that
field is positive and tighter than `record_gradient`. What can move a
trajectory, and what cannot:

| Commit | What changed | LJ `recommended` / `derived` |
| --- | --- | --- |
| `3cf6d4e1` | Packing-bank distance check is one `let` chain. The update-or-return condition is the same. UI stderr fixtures only. | Does not move a trajectory. |
| `ef05587d` | `observe_witness`, `target_found_below`, witness ceiling. Callers are `water_hexamer` only. | Does not move an LJ trajectory. |
| `1d4dc2ea` | Names the prism reoptimisation tolerance and a witness Good-Turing stop. | Does not move an LJ trajectory. Water can use both. |
| `ea216b41` | `Ledger::replace_best` and `Ledger::grant`. `answer_gradient` defaults to 0. | No caller on the LJ search while the tolerance stays 0. |
| `a7b06876` | After the search, Euclidean LBFGS to `answer_gradient`, with the extra calls granted. | Does not run when `answer_gradient` is 0. |
| `d40f9f8f` | `WATER_START_XYZ` whose centred monomers match the built-in water is repacked from that template. An overlapped start is walked apart. | LJ does not read that file. Water does. |
| `cfe6f72b` | Stretched O-H bonds are held off the external polish. | Water polish only. |
| `cb1d8ece` | CREST `--opt extreme` after LBFGS when the answer is outside the IRA gate. | Water polish only. |
| `c4fcd7b8` | The outside polish is printed on the seed report. | Report only. |
| `dabee1ce` | The gated polish keeps the first accepted iterate inside the gate, including a start that is already inside. | Runs only when `answer_gradient` is positive. Water sets that field when `WATER_POLISH_EXTERNAL=1`. |
| `66f64a69` | Every improving `Ledger::record` is an encounter. `force_to_hit` reads that list, at `Ledger::spent` from the record. The search loop still pushes its own rows and does not read the encounter list back. | Changes the score. Does not change proposals, the RNG, or the incumbent geometry. |

The audited paper pin stays `36086e98`. `lj_cell` is not retargeted.
`lj_hit_scoring` builds `paper_controls` from `workflow/lj_hit_scoring/66f64a69.patch`
plus a `PAPER_ONE_SEED` filter that skips other seeds in the same process.
Release LTO is off. This host's rustc is 1.88.0. The reference run's binary was rustc
1.99.1, sha256
`4e0539cd0f5ac82c8379e504595c76e952185825d05ca9acc516000956727ee0`,
on CPU model 207 with no OpenBLAS. `paper_controls` does not link a BLAS.

## Where the LJ numbers came from

A v12 `paper_controls` log is not the source of any row below. The reference run's
report is that a clean build of `2f126af0` hashes to `38c4e951...` rather
than the v12 pin `e0cf4f4c...`, and that fresh reruns disagree with those
logs on 13 LJ75 recommended seeds and 8 LJ75 derived seeds. Nothing in
the seals or the paper tables is relabelled, because none of those rows
were labelled as that log.

`results/paper/lj.tex` has no numeric LJ row. `board.json` has no `rows`
field, so the table's status is `absent`. The `lj_cell` numbers live in
`resources/lj-produced/board.json` and in the LJ search section above.

| Number | Where it is printed | Source | Binary sha256 |
| --- | --- | --- | --- |
| LJ38 recommended PAR-2 805.5972222222222, 72/72 | `lj_cell` seal, `board.json` | Snakemake `lj_cell` on `36086e98`, `lj_board` | `ebefa9557ae57fd7d898842fa05af7503e204c34555a6935bf04073412ab3d05` |
| LJ38 derived PAR-2 813.375, 72/72 | same | same | same |
| LJ55 recommended PAR-2 17128.583333333332, 48/48 | same | same | same |
| LJ55 derived PAR-2 25385.270833333332, 48/48 | same | same | same |
| LJ75 recommended PAR-2 32363.98, 200/200 | same | same | same |
| LJ75 derived PAR-2 27107.045, 200/200 | `lj_cell` seal and the GMIN headline | same `lj_cell` run. The v5 CSV expect is the same digits and is a separate handoff row, not this seal | same |
| LJ98 recommended PAR-2 928259.9583333334, 47/48 | `lj_cell` seal | same | same |
| LJ98 derived PAR-2 1313909.1041666667, 47/48 | same | same | same |
| GMIN LJ75 call PAR-2 58029.630, 200/200 | `competitor_cell` | Snakemake on the OptBench binary, not an anneal log | `ea3b030cb10381bb9092f1fbc6310b469ddcae982f7a9eed87380b137915fdd4` |
| Wales svn LJ75 call PAR-2 80459.495 | seal `notes` only | later Wales tree on this host, not v12 | `e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd` |
| LJ38 seed 2000 best `-173.9277113610126`, calls 478, both presets | `lj_trace.tex` | Snakemake `lj_trace` on `36086e98` plus `trace-entropy.patch` | `b76ae2e70931c362fdf50bbe42455e04dfd1a0bf5729270044cb80ceff5bc0f4` |
| entropy_t PAR-2 in `entropy_t.tex` (16 cells, for example LJ75 derived fixed 2654280.250000) | `entropy_t.tex` | Snakemake `entropy_t` on that same `ljrunner` | same `b76ae2e7...` |
| entropy.tex PAR-2 (16 cells, for example LJ75 recommended fixed 3158341.0, derived fixed 2141186.8125) | `entropy.tex` | `verified-from-handoff` Reference entropy-T v2 CSVs. `entropy_summary` does not launch a search. Not a v12 log. Binary hash is not in the handoff | not recorded |
| v5 board expects, including LJ75 derived `27107.045` and LJ55 derived `21955.083` | `resources/campaigns/lj-v5/repro.yaml` | `verified-from-handoff`, `launches_searches: false`. LJ55 derived does not match the `lj_cell` seal. Not a v12 log | not recorded |

`entropy_t_per_seed` stays `verified-from-handoff`. The rule grid above is
a different binary and is not a relabel of those CSVs.

## The 66f64a69 campaign

`lj_hit_scoring` ran all 240 `paper_controls` seeds on this host. The
binary sha256 is
`d339e585ddf407c7ef2d41c97e8200cf04be084c91d6fe82b824e9fdc0965904`,
rustc `1.88.0 (6b00bc388 2025-06-23)`, one thread, hardware digest
`03c00a95136bbd5214f87f60db5709519d2cd728a6cbe1e33b4c10cf5c0f12ec`
(Intel Xeon family 6 model 173 stepping 1). The reference run's scored binary is
`4e0539cd0f5ac82c8379e504595c76e952185825d05ca9acc516000956727ee0`,
rustc 1.99.1, CPU model 207. `paper_controls` does not link a BLAS.

Every seed matches the reference run's `lj/` log on `best`, `force_count`,
`force_to_hit`, and `hit`. The differing-seed list is empty.

| Block | Hits | Median `force_to_hit` | PAR-2 |
| --- | --- | --- | --- |
| LJ38 recommended | 72/72 | 1814.5 | `43691/24` = 1820.4583333333333 |
| LJ38 derived | 72/72 | 1886.0 | `66079/36` = 1835.5277777777778 |
| LJ75 recommended | 38/48 | 1214956.5 | `66055079/24` = 2752294.9583333335 |
| LJ75 derived | 43/48 | 1631324 | `18740629/8` = 2342578.625 |

The median is `statistics.median` of `force_to_hit` over hits. PAR-2
charges twice the budget on a miss.

The GMIN comparison uses these 48-seed LJ75 figures against the OptBench
call PAR-2 58029.630 (binary `ea3b030c...`) and the svn call PAR-2
80459.495 (binary `e1a870dd...`). Derived over OptBench is
`40.36866381881118318348747011`. Recommended over OptBench is
`47.42913160627309416471091291`. Both ratios are above 40. That
comparison is `paper_controls` against GMIN. It is a different driver
from the 200-seed `lj_cell` headline, as the next section records.

## Why the two LJ75 numbers disagree

`lj_cell` derived is 200/200, PAR-2 27107.045. `lj_hit_scoring` derived
is 43/48, median `force_to_hit` 1631324, PAR-2 2342578.625. Scoring on
`66f64a69` can only add a hit to a search that already ran. These two
cells are not that search. The first 48 `lj_cell` seeds, 2000–2047, are
already 48/48 with PAR-2 25266.041666666668 and median calls 20503.5.
The extra 152 seeds are not the gap.

| Field | `lj_cell` | `lj_hit_scoring` |
| --- | --- | --- |
| Seeds | 2000–2199, 200 of them. The first eight are 2000–2007 | 2000–2047, 48 of them. The same first eight |
| Budget | 4000000 | 4000000 |
| Start | `random_cluster(n, 0.7, min_separation)` on one `StdRng(seed)`, and that RNG continues into the hop. The sphere radius is `(3n/(4π·0.7))^(1/3)` = 2.946399. Seed 2000 places 75 points, maximum radius 3.008721, minimum pair 0.851107 | `random_cluster_in_radius(n, start_radius(), min_separation)` on one `StdRng(seed)`, then a second `StdRng(seed)` for the hop. `start_radius` is `0.9·n^(1/3)` = 3.795447. Seed 2000 places 75 points, maximum radius 3.867192, minimum pair 0.869357 |
| Reference | −397.492331 | −397.492331 |
| Tolerance | 0.001, and `Ledger::stop_below` stops at the first record that reaches it | 0.001. The driver does not install `stop_below`. The run spends the budget |
| Preset `config_digest` | `0d16a4ef5fda5373e07b0322becddbea6861a97974d04bd37781c0a6c7ac1fc4` | the same digest. `Config::derived(75)` is the same JSON. `hmc` is unset |
| Environment | `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `RAYON_NUM_THREADS` all `1` | the same five caps, plus `PAPER_ONE_SEED`, `PAPER_OUT`, and `GIT_DIR`. Those three do not enter the hop |
| Binary | `lj_board`, default features, no BLAS, sha256 `ebefa9557ae57fd7d898842fa05af7503e204c34555a6935bf04073412ab3d05`, commit `36086e98`. Entry is `cluster_search::search`: the preset's `warm_relax` (two-phase surface, screening predictor, `gtol = record_gradient`) | `paper_controls`, default features, no BLAS, sha256 `d339e585ddf407c7ef2d41c97e8200cf04be084c91d6fe82b824e9fdc0965904`, commit `66f64a69`. Entry is `run_with_gradient` with a plain `WarmLbfgs::default()` closure (`gtol` 1e-6, bare Lennard-Jones, no two-phase penalty) |
| PAR-2 | Mean of the charged count at the stop. On a hit that count is `calls_to_hit`, and `force_count` equals it. A miss would charge `2 × budget`. All 200 hit, so PAR-2 is the mean of those counts, 27107.045 | Mean of `force_to_hit` on a hit and `2 × budget` on a miss. `force_count` is the full budget on every seed and is not the PAR-2 term. Five misses produce 2342578.625 |

The field that opens the gap is the relaxation closure. The preset JSON
names the two-phase surface. `warm_relax` applies it. The
`paper_controls` closure minimises the bare potential and never reads
`cfg.surfaces`. `66f64a69` is not what moves these seeds: the cell
driver compiled on that commit reproduces the `36086e98` seal.

`workflow/lj_hit_scoring/lj_cross.rs` is the instrument, built as an
example on `66f64a69`. `cell` is the `lj_board` entry. `paper` is the
`paper_controls` entry with `stop_below` added, which ends the run at
the first hit and leaves the path up to that hit unchanged. `cell-start`
keeps the density-0.7 start and the continued RNG, and uses the plain
closure. `paper-start` keeps the container start and uses
`cluster_search::search_from`.

| Seed | `cell` best, calls | `lj_cell` seal | `paper` best, calls | `paper_controls` `force_to_hit` |
| --- | --- | --- | --- | --- |
| 2000 | −397.491854, 11380 | −397.491854, 11380 | −397.492331, 475874 | 475874 |
| 2001 | −397.491663, 4606 | −397.491663, 4606 | −397.492331, 1631324 | 1631324 |
| 2002 | −397.491833, 15768 | −397.491833, 15768 | −397.492331, 2195815 | 2195815 |
| 2003 | −397.491627, 10404 | −397.491627, 10404 | −397.492331, 2096102 | 2096102 |
| 2004 | −397.491576, 41305 | −397.491576, 41305 | −397.492331, 729783 | 729783 |
| 2005 | −397.491917, 12944 | −397.491917, 12944 | −397.492331, 369827 | 369827 |
| 2006 | −397.491744, 5052 | −397.491744, 5052 | −397.492331, 801102 | 801102 |
| 2007 | −397.491578, 56646 | −397.491578, 56646 | −397.492331, 1915671 | 1915671 |

Every `paper_controls` best on these seeds is −397.492331. Swapping the
whole driver lands on the other block. Swapping only the start does not.
Seed 2000 with the cell start and the plain closure takes 1037274 calls
to best −397.492331. The same eight seeds with the container start and
`search_from` hit in 13584, 23489, 16934, 3257, 58327, 8362, 2467, and
67051 calls. Those counts sit with `lj_cell`. The plain closure is what
stretches a seed from about 10⁴ calls to about 10⁶.

GMIN's LJ75 row is the OptBench file: `TARGET -397.4923304165`,
`EDIFF 0.001`, `MAX_NPCALL 4000000`, `SYMMETRISE`, and the 200 published
coordinate files. `coords.1` has maximum radius 2.55919548826736 and a
closest pair at 0.15824505316939644. The budget, the reference, and the
tolerance match `lj_cell`. The starts are random in both campaigns and
they are not the same points. `lj_cell` draws a non-overlapping cluster
in a ball of radius 2.95. GMIN's file contains overlaps. `paper_controls`
also refuses pairs closer than 0.85, and that driver is the slow one, so
the separation constraint is not the 86×. LJ75 does not receive the
named-lattice reseed; that reseed is installed only at 38 points.
`lj_cell` is the preset against GMIN's 200 starts. 27107.045 is under
half of 58029.630. The 48-seed `paper_controls` figure is the driver
that drops the two-phase relaxation, and that figure is the one at
about forty times GMIN.

## LJ55 derived, 21955.083 and 25385.27

The v5 expect 21955.083 is the mean of `force_count` in
`lj55-derived-seeds-2000-2047.csv`. All 48 rows hit, `force_count`
equals `force_to_hit`, and the budget column is 400000. The exact mean
is 21955.083333333332. v4 has the same best energies and the same call
counts. v4's digest is
`82deeca1b076ae1d1680521cd04b19fa8825e75183c2f68215b1e9d25a456ca9`, which
is the `lj_cell` seal's digest. v5 prints
`b69668cd02102e18e839c2a53dfc87e9612837aa0392ed7094e8f80469310b69` and
the trajectories still match v4, so that digest string is not what
moved the seeds.

`benchmarks.yaml` sets the LJ55 budget to 1000000. The seal at that
budget, same binary, same digest, same seeds, is 48/48 and PAR-2
25385.270833333332. Twenty-six seeds match the 400000 CSV on energy and
calls. Twenty-two call counts differ, and twenty energies differ. No hit
flips. `Config::derived` sets `budget_window`, and the temperature floor
is `barrier / ln(remaining)`, so the ledger budget is in the schedule
from the first uphill rejection.

Rerunning `lj_board` at budget 400000 on the seal binary reproduces all
48 v5 rows on best, hit, and `force_count`, and the PAR-2 is
21955.083333333332. The budget is the field.

## Water on 66f64a69

`d40f9f8f` repacks a `WATER_START_XYZ` whose centred monomers match the
built-in template, then walks an overlapped start apart. The independent
sample always sets that file, and the `36086e98` port uses the file
coordinates. `cfe6f72b`, `cb1d8ece`, and `dabee1ce` change the external
polish, which runs only when `WATER_POLISH_EXTERNAL=1` sets
`answer_gradient`. The independent sample needed a rerun on `66f64a69`.

`water_66` ran seeds 0-95 at budget 4000, gate `0.784112`, hardware
`03c00a95...`. The binary is `results/water-env/bin/water_hexamer_66`,
sha256
`64579967def34252c36a1a2262e5cb26352bd6deac5edc8f09ff94dd4d978b0d`.
The sealed `water_hexamer` stays
`1c9c975172d057ca390d471a661034023601f868c87895ae987449b964a18b03`.
CREST seals are the existing independent runs, binary
`57857d81dd5bc363081c285d756b18aad02679abce52ae797a38069ab774324b`,
51/96 hits. The default arm leaves `WATER_POLISH_EXTERNAL` unset and
spends 4000 calls on every seed. The fair arm measures the polish, then
reruns the search in a fresh process so the total stays at most 4000.
Eight fair seeds finish under 4000. The maximum fair `force_count` is
4000.

| Arm | Hits | Both | Only anneal | Only CREST | Neither | McNemar exact p | Newcombe 95% (6 d.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| default | 50/96 | 31 | 19 | 20 | 26 | 1.0 | (−0.136774, 0.116457) |
| fair (a) | 83/96 | 42 | 41 | 9 | 4 | 5.614100093254137e-06 | (0.198386, 0.452391) |

The full Newcombe intervals are (−0.13677376874763675, 0.11645658719981747)
and (0.19838588484583589, 0.4523914446184444). The difference is anneal
minus CREST: −1/96 on the default arm and 32/96 on the fair arm.

Every seed's best energy differs from the sealed `36086e98` default.
Fifty seeds keep the same hit. Forty-six flip. Sealed hit, then the new
hit: 0 T→F, 1 T→F, 6 T→F, 7 T→F, 11 F→T, 12 T→F, 14 F→T, 17 T→F,
19 T→F, 20 T→F, 21 F→T, 22 F→T, 23 F→T, 24 T→F, 25 F→T, 26 T→F, 27 F→T,
29 F→T, 32 F→T, 33 F→T, 41 F→T, 42 T→F, 43 T→F, 44 T→F, 46 T→F, 47 T→F,
52 T→F, 54 T→F, 55 T→F, 58 T→F, 59 T→F, 60 T→F, 67 F→T, 76 T→F, 78 F→T,
79 F→T, 80 F→T, 81 T→F, 82 F→T, 84 T→F, 85 T→F, 86 T→F, 88 F→T, 92 T→F,
93 F→T, 95 T→F. `start_spread_steps` is 0 on 65 seeds and positive on
the other 31, and the best energy still moves on the spread-0 seeds.
The sealed independent rows stay the `36086e98` measurement.

## CUTEst and SOTA figures

`cutest_figures`, `cutest_summary`, `sota_table`, and `sota_summary` exist.
Smoke does not execute them. Their seals are `absent`.
