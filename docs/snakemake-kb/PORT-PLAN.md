# Port plan: anneal JCC benchmarks as Snakemake rules

This is the concrete plan a later agent should implement. It follows `BEST-PRACTICES.md` and the defects in `REPO-AUDIT.md`. Do not implement it by editing `campaign.smk` in place and adding more `$HOME` paths.

Snakemake behaviour assumed: 9.20 through 9.27, Slurm plugin 2.8.0, metadata format 7. Pin `snakemake-minimal>=9.20,<10` and a 2.8.x Slurm plugin in `pixi.toml` before adding rules.

## 1. Target layout

```
workflow/Snakefile
workflow/rules/common.smk
workflow/rules/proofs.smk          # move proofs, contracts, tla, exp1–4
workflow/rules/cutest.smk          # move cutest_* and sota_*
workflow/rules/lj.smk
workflow/rules/morse.smk
workflow/rules/molecular.smk       # water, CREST comparison
workflow/rules/surfaces.smk
workflow/rules/competitors.smk     # GMIN, CSA, BCGA, PT, PA, minima hopping
workflow/rules/ablations.smk       # entropy / temperature / mechanism arms
workflow/rules/metals.smk          # Si, Pt, Au Sutton-Chen
workflow/rules/paper.smk
workflow/schemas/config.schema.yaml
workflow/scripts/seal_job.py       # zstd, SHA256SUMS, hw.json, TERMINAL_OK
config/benchmarks.yaml             # or sections inside config.yaml
profiles/{builder,terra,terra-local,elja}/config.yaml
```

`workflow/Snakefile` only:

- loads `configfile`
- validates the schema
- `include`s the rule modules
- defines `rule all` and named family targets with no wildcards

`campaign.smk` and `occupancy.smk` stop being `-s` entry points once their rules live in `workflow/rules/lj.smk`. Keep the shell bodies. Change the path and seal handling.

`rule all` gains one paper target per family plus the existing CUTEst products. A family target's input is the sealed manifest of every cell, not the raw directory.

## 2. Config

`workflow/schemas/config.schema.yaml` (JSON Schema 2020-12). Validate from `common.smk`.

Top-level keys:

- `anneal_dir` (path, default `anneal`)
- `anneal_commit` (64-hex, optional if `.gitrepo` is the pin; the schema requires one of them)
- `results_dir` (path inside the work tree for small outputs)
- `out_root` (absolute or profile-provided path **outside** the git work tree for raw traces and zstd blobs). No default.
- `source_tree` (path to the anneal checkout the job runs). No `$HOME` default.
- per-family blocks listed below

Smoke file sets `seeds: 1` and tiny budgets and must validate.

Integer lists live in the YAML file. Do not pass them as `--config`.

## 3. The seal helper

One Python script, `workflow/scripts/seal_job.py`, called as the last command of every scientific shell (or as a local rule whose input is a sentinel the cluster job wrote). It:

1. Refuses to run if `out_dir` contains a symlink or a `..` component (`artifact_integrity.py` policy).
2. Writes `hw.json` into `out_dir` **before** hashing, so the hash covers it. Fields (all strings or integers, no nodename):
   - `cpu_model`: from `/proc/cpuinfo` `model name` (first unique line)
   - `slurm_job_id`: `SLURM_JOB_ID` or empty if local
   - `slurm_partition`: `SLURM_JOB_PARTITION` or empty
   - `mem_mb`: the job's requested `mem_mb` (0 allowed and meaningful)
   - `runtime_min`: requested runtime in minutes
   - `snakemake_version`: `importlib.metadata.version("snakemake")`
   - `anneal_commit`: the param, not a file in the shared tree
   - `config_sha256`: hash of the campaign config file
   - `seed`, `budget`, `system`, `method`, `mechanism`
3. Builds a deterministic file list (LC_ALL=C sort, regular files only).
4. Writes `raw.tar.zst` **outside the git work tree** (`out_root/archives/...`). `zstd -19 -T1` of a tar with `--owner=0 --group=0 --mtime=0 --numeric-owner` and a stable order. One archive per job.
5. Writes `SHA256SUMS` covering every file that remains in the small output directory and the archive's digest. Closed world: the verifier from `artifact_integrity.py` must accept the directory.
6. Writes `TERMINAL_OK` only after verification. Payload can stay a one-line marker. The calibration marker is an empty file; either is fine if the verifier and the tests agree. Prefer a one-line `ok` so a partial write is obvious, and update `finalize_production.py` only if it hashes that payload (it does: `TERMINAL_PAYLOAD`). Match the existing payload.
7. Copies `SHA256SUMS`, `hw.json`, `TERMINAL_OK`, and the benchmark JSONL into the Snakemake output directory inside `results/`. Those four are what git and downstream rules see. The zstd blob is not.

The cluster shell `touch`es the `.sealed` output **after** `seal_job.py` exits 0. `campaign.smk` does not do this today. Occupancy does.

`log:` and `benchmark:` paths live next to the seal, same wildcards, and are listed in `SHA256SUMS`.

No `cache:` on any of these rules.

## 4. Profiles

Add `set-resources` entries. Do not leave resources only in the rule.

Suggested starting points, taken from the profiles and rules that already run. Minutes and decimal MB.

| Rule | elja | terra |
|---|---|---|
| `cutest_shard` | runtime 300, mem_mb 12000, cpus 1 | runtime 300, mem_mb 4000, cpus 2 |
| `sota_shard` | runtime 720, mem_mb 16000, cpus 4 | runtime 1440, mem_mb 5000, cpus 4 |
| `occupancy_ensemble` | partition `48cpu_192mem`, runtime 5760, nodes 1, tasks 48, cpus 1, mem_mb 0, `slurm_extra: --hint=nomultithread` | do not submit this rule; terra's node is 32 cores. Fail the target if the profile is terra. |
| `lj_ensemble` (today's `ensemble`) | partition `s-normal`, runtime 2880, cpus 5, mem_mb 16000 | partition `long`, runtime 2880, mem_mb 16000 only if the node has it; terra's profile comment says 46 GB on the node, so mem_mb 16000 is possible but jobs must stay at `jobs: 2` for that rule |
| `cluster_cell` (Morse, competitor, metal, one seed) | runtime 1440, mem_mb 8000, cpus 1 | runtime 1440, mem_mb 4000, cpus 1 |
| `crest_ref` / external binary | runtime 2880, mem_mb 16000 | same caution as lj_ensemble |

elja account `chem-ui` stays in `default-resources`, not in the Snakefile. terra has no account line today. Do not invent one.

`slurm-no-requeue: true` on both Slurm profiles if `restart-times` stays above 0. Prefer `restart-times: 0` for search rules. Incomplete jobs are rerun because `rerun-incomplete: true` and the seal is absent. Plugin 2.8.0 is the release that added `slurm-no-requeue` and `slurm-disable-memory-fudge`.

Do not submit `occupancy_ensemble` as a Slurm array. The default array path calls `apply_mem_fudge`, and a job that omitted `--mem` (`mem_mb: 0`) then gets `--mem` appended. Set `slurm-disable-memory-fudge: true` on any profile that does use arrays on a partition whose memory comes from the allocation rather than from `--mem`.

Set `threads` to the same integer as `cpus_per_task` on every cluster rule. Snakemake exports `OMP_NUM_THREADS` and the BLAS and MKL variables from `threads`, and the default is 1. A rule that only raises `cpus_per_task` still runs the search on one OpenMP thread. Do not set `cores:` on the Slurm profiles. `--cores` still caps `threads` on the remote job, and `cores: all` is the login node's CPU count.

Keep `slurm_extra` to flags the plugin does not already emit. `--hint=nomultithread` is fine. `--job-name`, `--mem`, `--time`, `--account`, and `--partition` are rejected in 2.8.0.

The vendor pin in `params` is a plain commit string, not a path from `workflow.source_path()` and not a value that contains braces. Wildcard values do not contain commas.

Submit Snakemake from the host environment, not from inside an Apptainer image. A 9.22 image has been reported to hand the image's Python path to the compute node.

Do not add `profiles/default`. A bare run of `workflow/Snakefile` loads that directory on its own. Keep using `--profile` with the named directories.

Shell commands run under `set -euo pipefail` unless `shell.prefix` replaces it. Do not set `shell.prefix` in these Snakefiles. A pipeline that should tolerate a non-zero status has to spell that itself.

`--stats` is not a flag on this checkout. Paper tables come from rule outputs. Do not put `--stats` in a profile.

Every Snakefile ends with a newline. Through 9.25.0, a file whose last line is an f-string and that lacks the newline raises `SyntaxError`.

Do not import a module and override a single rule from it. On 9.23.1 that override has been reported to run the module's last rule. Do not use `pipe()` or `service()` with wildcard consumers. A remote group job of that shape fails on 9.27.0. A local dry-run can draw groups that the local executor will run as separate jobs. Do not group these benchmarks.

Snakemake deletes declared outputs and logs before the job body runs, unless the output is flagged `update`. The seal script must recreate `SHA256SUMS`, `hw.json`, and `TERMINAL_OK` every attempt. Do not declare the raw trace directory as the rule output. A non-empty directory that is not marked `directory()` is not removed.

`keep-going: false` on every profile, or the paper rule requires every cell's seal and fails if one is missing. The second is already how `sota_combine` works. Use it for the new combiners and set `keep-going: true` only on the cluster profiles if a multi-day matrix should not abort on the first bad cell. Document the choice in `profiles/README.md`. Builder is `false` today. Do not silently flip it.

Local profiles set `cores`. Slurm profiles do not.

## 5. Family rules

Wildcard pattern for a cell, unless a family says otherwise:

```
{family}/{system}/{method}/seed-{seed}/SHA256SUMS
```

`system`, `method`, and `seed` are constrained. `params` repeats them as integers so metadata stores numbers, not only path text.

### 5.1 LJ clusters

Rule module `workflow/rules/lj.smk`.

Systems and references (energies are the published values already in the tree; put them in config so the analyzer and the rule share one file):

| System | Energy | Where it lives now |
|---|---|---|
| lj13 | -44.326801 | `cluster_bench.rs` `reference` |
| lj38 | -173.928427 | both |
| lj55 | -279.248470 | `cluster_bench.rs` |
| lj75 | -397.492331 | both; hard campaign and occupancy |
| lj98 | -543.665361 | both; hard campaign and occupancy |
| lj102 | -569.363652 | `analyze_hard_lj.REFERENCES` |
| lj104 | -582.086642 | `analyze_hard_lj.REFERENCES` |

Two rule shapes, because the runners differ:

- `lj_cell`: one seed of `cluster_bench` (`lj`) or `lj_cluster_search` for sizes that are not the paired ensemble. Output is one seal. Budget and seed come from config.
- `lj_ensemble`: today's paired shared/control campaign (hard LJ75/98/102/104) and the occupancy ensembles (LJ38/75/98, 48 replicas). Keep the shell of `elja_jcc_lj_ensemble.sh` / `occupancy_pilot.py`. Fix the seal touch, the commit file, and the paths. Ensemble index is a wildcard. Arms `shared` and `control` (or `on`/`off` for mechanism probes) are wildcards, not a Python dict closed over at parse time from a single global.

Calibration radii in `results_jcc/calibration/lj*.json` are **inputs** of the ensemble rule, `ancient()` so a retouch does not rerun, and their digest is already in `SHA256SUMS`. The rule fails if the JSON is absent. It does not recompute the radius inside an untracked `$HOME` path. `ancient()` has been reported to hide a downstream job whose own output is missing when the only link from a rerun is that ancient file. If a seal is absent after an upstream rerun and the dry-run skips the cell, run once more before treating the cell as done. The recheck in `#4338` was not confirmed in checkout `1c67a66`.

Reference point files under `development/jcc/reference/` are inputs of the calibrator only. Search rules must not list them. The development README says held-out searches never read them. Keep that.

### 5.2 Morse

Rule module `workflow/rules/morse.smk`. Driver: `anneal/examples/cluster_bench.rs` with spec `morse:{rho}`.

The driver scales the container by the potential's `r_min`. Do not reuse LJ box constants.

Cells: rho in {6, 10, 14}, N in {38, 55, 75}. References already corrected in `cluster_bench.rs` (bold Doye–Wales entries; the comment records two earlier wrong bars):

| rho | key `round(rho*2)` | N=38 | N=55 | N=75 |
|---:|---:|---:|---:|---:|
| 6 | 12 | -157.477108 | -250.286609 | -351.472365 |
| 10 | 20 | -145.849817 | -225.814286 | -322.643558 |
| 14 | 28 | -144.321054 | -220.646208 | -318.407330 |

Copy these numbers into config. Do not parse the Rust comments at runtime.

Seeds and budget default to the driver's (budget 400000, 8 seeds) unless the paper table says otherwise. Each seed is a job. A local rule stacks the per-seed JSON into the family table.

### 5.3 Water versus CREST

Rule module `workflow/rules/molecular.smk`.

In-tree driver: `anneal/examples/molecular_cluster.rs`. Analyzer: `workflow/jcc/analyze_molslab.py`. Targets and energies:

| System | Energy |
|---|---|
| h2o2 | -276.168547 |
| h2o4 | -553.064301 |
| h2o6 | -829.846965 |
| cuh2 | -415.971529 |

`cuh2` is the slab/molecular analyzer's surface-side target. The water rule covers h2o2, h2o4, h2o6. `cuh2` is declared on the surface module so it is not run twice.

CREST is not in the tree. Rules:

- `water_anneal`: one ensemble per system, existing mol/slab runner and analyzer. 24 paired ensembles is what `finalize_production.py` requires for a molecular system. Encode that count in config and make the combiner require it.
- `water_crest`: shell calls `config.crest_bin`. If the key is missing or the file is not executable, the shell exits 2 before any write. Reference geometries and energies are inputs (published CREST outputs checked into `resources/crest/` or passed via `out_root` and hashed). They are not generated by anneal.
- `water_compare`: local rule. Inputs are both seals. Output is a table row: best energy, evaluation count, first-encounter charge, and the signed gap to the CREST reference. No new statistics. The paired four-cell posterior stays in `analyze_molslab.py`.

### 5.4 GOFEE equal-wall

No driver and no GOFEE source in the vendored tree.

`gofee_cell` calls `config.gofee_bin` with the same budget as the matching anneal cell (equal evaluation wall, not equal cluster walltime). The rule exits 2 if the binary is absent. It writes the same ledger columns as `lj_cell` (energy, charged evaluations, seed, status). A paper row is "not run" when the seal is absent. The combiner must not invent a zero.

Equal-wall means the config carries one `budget` integer consumed by both the anneal rule and the GOFEE rule. It does not mean a bash `timeout` wrapper. Walltime is a Slurm `runtime` and is allowed to differ.

### 5.5 Entropy and temperature ablations

`workflow/rules/ablations.smk`.

`campaign.smk` already models a mechanism as an environment flag with on/off arms (`CATALOG_HISTO_SCREEN` and friends). Generalise that:

- wildcard `mechanism` constrained to the paper's list (histogram screen, entropy slope, temperature schedule — the names come from `cluster_hopping` config, not new strings invented here)
- wildcard `arm` in `on|off`
- `params.flag` is `1` or empty, passed as an env var inside the job directory
- the commit is written to `{output_dir}/SOURCE_COMMIT`, and `JCC_SOURCE_COMMIT_FILE` points there

Do not add a new Rust binary per ablation. The mechanism is a flag on the ensemble runner.

Each arm is a separate rule application so Snakemake never runs on and off in one shell that could share a catalog. The paired analyzer is a local rule over the two seals.

### 5.6 Competitors

`workflow/rules/competitors.smk`. One interface: `competitor_cell` with wildcard `method`.

| Method | Driver in this tree | Rule behaviour |
|---|---|---|
| CSA | `csa_cluster` via `lj_cluster_search.rs` and `cluster_bench.rs` | call the example with the CSA path it already has; params record the bank config |
| PT | `parallel_tempering` (library; portfolio uses it) | call the portfolio/PT entry the algebraic comparison already uses when the cell is a cluster, or a thin example if the paper cell is a cluster rather than CUTEst. Do not shell into library functions from Python unless `anneal` exports them. If no CLI exists, the rule's script is new code and the plan stops at "add a CLI that prints the ledger"; do not embed the sampler in the Snakefile |
| minima hopping | `src/methods/minima_hopping.rs` | library only. Same as PT: a small example binary, then a rule. There is no stable `mh` flag documented in the first part of `lj_cluster_search.rs`; do not pass a flag that was not verified |
| Wales–Doye BH | `anneal/experiments/reference/wales_doye_bh.py` | `script:` or a one-line shell. This one is callable today |
| GMIN | absent | `config.gmin_bin`, exit 2 if missing |
| BCGA | absent | `config.bcga_bin`, exit 2 if missing |
| PA | absent | `config.pa_bin`, exit 2 if missing |

Every method that does run writes the same columns: `system`, `method`, `seed`, `budget`, `best_energy`, `evaluations`, `status`, `anneal_commit`. The paper table is a local rule over those JSON files. Missing methods are omitted rows with status `absent`, produced by a local rule that reads the config, not by a successful cluster job.

### 5.7 Si, Pt, Au (Sutton-Chen)

`workflow/rules/metals.smk`.

`PairKind` has two variants. Sutton-Chen is not one of them. Rules `metal_cell` with wildcard `system` in `si|pt|au` call a binary named in config (`metal_bin`) and read a reference energy from `resources/metals/{system}.json`. Until the potential exists, the binary is missing and the job exits 2.

Do not approximate Sutton-Chen with Morse. A wrong potential with a right-looking seal is worse than a missing row.

When the potential lands, it should be a new `PairKind` or an rgpot driver, with the published reference as an input file, and the rule should start using it without a Snakefile change beyond the config path.

### 5.8 Surfaces

`workflow/rules/surfaces.smk`.

Driver: `anneal/examples/slab_adsorption.rs` (CON file, free adsorbate). Analyzer target `cuh2` at -415.971529 stays the paired mol/slab campaign, not a second implementation.

Additional surface cells are wildcards `slab` × `adsorbate` × `seed`. Inputs are the CON file and the free-adsorbate reference (small, committed under `resources/surfaces/` or hashed if large). Outputs follow the seal helper.

If a CON file is not in the repo, the rule fails at DAG build (missing input), which is the right failure. Do not download it inside the shell.

### 5.9 CUTEst algebraic comparison

Leave the science in `cutest_shard`, `sota_shard`, and their combiners. Move the rules into `workflow/rules/cutest.smk` without changing flags. Replace the unused-looking `vendor_pin` param with a local rule that writes `results/vendor.pin` from `.gitrepo`, and make `sota_shard` take that file as an input. Update `test_shard_vendor_pin.py` in the same change. Until that change, keep the param.

`rule manifest` becomes a call to the closed-world verifier over the declared output list, not `find`.

## 6. Paper tables and figures

`workflow/rules/paper.smk` rule `paper_tables` inputs:

- existing `sota_table.csv`, `sota_table.tex`, `sota_table.org`, three CUTEst figures
- each family's sealed summary JSON (one per system, produced by the existing analyzers or a thin wrapper)

Outputs:

- `results/paper/tables/*.tex` and `*.csv`
- `results/paper/figures/*.png` or `.pdf`
- `results/paper/SHA256SUMS`
- `results/paper/MANIFEST.txt` listing those files only

The TeX is generated from the JSON. Hand-edited numbers are not a rule output. `results_split/` remains the curated deposit of the CUTEst supporting information. A new `results_jcc/paper/` (or a documented extract) holds the committed hashes and the small JSON. Raw zstd stays in `out_root`.

`report:` captions may point at the TeX and the figures. They are optional and not the seal.

## 7. Provenance rule

Extend `write_provenance.py` inputs to include:

- `pixi.lock` (already)
- the schema file
- every committed `SHA256SUMS` under `results_jcc/` and `results/paper/`
- a concatenation of `hw.json` hashes (the files are small and are inputs)

Drop the nodename. Keep kernel and arch only if they can be obtained without it. CPU model stays in `hw.json`.

The provenance rule stays a `localrule`.

## 8. CI

Add to `.github/workflows/verify.yml`, still under Pixi:

- `snakemake --lint`
- `snakemake -n --cores 1 --configfile config/smoke.yaml`

The dry-run will fail until `out_root` has a smoke default that points at a temp directory inside the workdir and is gitignored. Put that default in `config/smoke.yaml` only. Full `config.yaml` leaves `out_root` empty so a laptop run fails closed instead of writing into the repo.

Do not dry-run the Slurm profiles in GitHub. Lint them by parsing `snakemake --profile profiles/elja -n` only if the runner has no Slurm, which will fail at submit time. Parsing is covered by a unit test that loads the YAML and checks the keys `executor`, `set-resources`, and `mem_mb: 0` on `occupancy_ensemble`.

## 9. Order of work

1. Pin Snakemake and add the schema. Dry-run the existing Snakefile. No science changes.
2. Fix seal creation, `SOURCE_COMMIT`, and `$HOME` in the LJ rules while moving them under `workflow/rules/`. One PR-sized change. Existing occupancy and campaign tests must still pass.
3. Replace `rule manifest`.
4. Add Morse, which has a driver and references. It is the template for a cell rule.
5. Add water and surfaces from the existing examples. CREST, GOFEE, GMIN, BCGA, PA, and Sutton-Chen rules land as fail-closed shells in the same modules so the paper table has a row for each, with status `absent` until binaries exist.
6. Wire `paper_tables` last, when at least LJ and CUTEst seals are real.

Each step is a Snakemake change plus a test that builds the DAG (`-n`) and a test that runs `seal_job.py` on a fake directory. Cluster submission is not required to merge the workflow structure.
