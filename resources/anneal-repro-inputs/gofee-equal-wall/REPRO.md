# gofee_equal_wall_cost_shares

Status: incomplete.

Another run owns this campaign, and that run stays on one machine. The rows must not be mixed with measurements from a different CPU model. `hardware.json` records family 6 model 207. This folder was packaged on family 6 model 173 and was not extended there.

This folder is the input for the Snakemake rule `gofee_equal_wall_cost_shares`. The rule needs one row per start with `gp_fit_s`, `relax_s`, `potential_s`, and `other_s`. Those columns are defined by `equal_wall.py` and are not in any file here. `gofee.csv` is absent. `budgets.json` is absent. No wall cap was formed. No number below is that cap.

## What is on file

`competitors.csv` has 272 rows. The only `code` is `GMIN`. The systems are `lj38` and `lj75`. The conflict CSV in the source directory has the same bytes as `competitors.csv` and was not copied again. `hardware.json` is the campaign's own hardware record: Intel Xeon family 6 model 207 stepping 2, 8 cores, 1 thread per core, cache 327680 KB, BogoMIPS 4800, KVM, pinning `os.sched_setaffinity` to one CPU id in 0-7, thread counts 1.

`equal_wall.py` is the campaign script, copied unchanged. It sets `NSTART` to 100 for LJ38 and 200 for LJ75. GMIN is serial basin hopping, seed `20261018` plus the start index. The template caps in the script are 2000000 on LJ38 and 1000000 on LJ75, and those are the `cap` values in the CSV. Anneal arms named by the script are `recommended` and `communicating`, budget 400000, seed equal to the start index. GOFEE seeds named by the script are `314159` plus the start index, window 0.001. The references named by the script are LJ38 `-173.928427` and LJ75 `-397.492331`. Those two strings are the `reference_energy` values in the CSV. Every seed in the CSV is `20261018 + index`.

`write_budgets` forms the wall cap only when LJ38 has 100 GMIN rows and 100 rows of each anneal arm, and LJ75 has 200 of each. The cap is the minimum of the GMIN median wall and the lower anneal-arm median wall. Anneal rows are absent, and LJ75 GMIN has 172 rows rather than 200, so that function would not write a budget.

The GOFEE clocks in the script are `gp_fit_s` (GPR train, minus the potential time inside it), `relax_s` (FastLBFGS, minus potential and GP time inside it), `potential_s`, and `other_s = wall_s - gp_fit_s - relax_s - potential_s`. Acquisition is not a separate timer. It is inside `other_s`. There are no rows to split.

## Partial medians of the rows that exist

These are medians of the rows on file. They are not the equal-wall cap.

| group | rows | expected | successes | errors | median wall (s) | min wall (s) | max wall (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lj38 GMIN bh | 100 | 100 | 98 | 0 | 20.690307985 | 1.114665094 | 150.2577616 |
| lj75 GMIN bh | 172 | 200 | 0 | 0 | 86.79108698499999 | 37.65594936 | 97.97857247 |

LJ38 indices 0-99 are all present. Two of them have `success` 0 and `force_calls` 2000000: index 74, energy `-173.2523754`, wall `150.2577616` s; index 84, energy `-173.2523743`, wall `57.33380562` s. The other 98 LJ38 rows have `success` 1.

All 172 LJ75 rows have `success` 0, `force_calls` 1000000, and `error` empty. Their energies run from `-396.2822416` to `-396.1262536`. The missing indices against 0-199 are 171, 172, 173, 174, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199.

The campaign was not extended. Optbench, AGOX, and GMIN are not installed for a continuation, and a continuation on a different CPU model would not belong to the run that owns these rows.
