# Anneal repro inputs

`docs/snakemake-kb/PORT-PLAN.md` is not in anneal_repro at `89552d8dc4d4ff6fd4a01309c5491ff4dda69630`. anneal develop used for the LJ38 calibration is `3381f5763f54a2eba142ac5d7eeed261bae57b28`. rgpot develop is `a928c5336b35acb06a80cd2f48c6e97a3a2fa91a`. The three v3 potential commits are not ancestors of that develop commit.

`paper-input-stubs.bundle` is the local branch `paper-input-stubs` at `97eec31da28372b5a8ff4029f32a9f5e27c6dc8c`. The bundle requires `89552d8dc4d4ff6fd4a01309c5491ff4dda69630`. That commit adds `workflow/paper_inputs.smk`. The file is not included by `workflow/Snakefile`. Each rule exits 2.

Each directory has `REPRO.md` and `repro.yaml`. The rule name is the first heading of `REPRO.md`. Large campaign bundles were not copied. The reference binaries and `libira.so` are stored uncompressed.

| directory | rule | status |
| --- | --- | --- |
| `entropy-T` | `entropy_t_per_seed` | complete |
| `gofee-equal-wall` | `gofee_equal_wall_cost_shares` | incomplete |
| `lj38-occupancy-calibration` | `lj38_occupancy_calibration` | complete |
| `lj150-budget` | `lj150_budget` | partial |
| `reference-minima` | `reference_minima` | complete |

`entropy-T` holds the v1 and v2 per-seed CSVs. v2 is the current law. The searches were not rerun.

`gofee-equal-wall` holds the GMIN competitor rows, the hardware record, and the campaign script. There is no `gofee.csv`, no anneal rows, and no wall cap. Another run owns that campaign on one machine. The rows are from family 6 model 207 and must not be mixed with another CPU model.

`lj38-occupancy-calibration` holds the 200 pairs, the signature, and the fitted census radius `6.29391953012823502e-5` from `lj_census_calibration` with base seed 3800000 and sigma 0.01. IRA is upstream master `4bb1319042d22181a7d86e342f809c055122865f`. `lj38.points` is the published Cambridge geometry and was not an input to that command.

`lj150-budget` takes the force-call budget `4000000` from every measured row. `wall_seconds` in those rows is elapsed time. The 50900 s figure in `asebh-go-v3/walls.md` is a different record.

`reference-minima` holds the three binaries, their stdout, the structures, and the deposited Sutton-Chen geometries. Literature comparisons are in that directory's `REPRO.md`.
