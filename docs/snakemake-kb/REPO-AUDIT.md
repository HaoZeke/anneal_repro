# Audit of anneal_repro against Snakemake practice

Repository HEAD this audit was written against: `89552d8dc4d4ff6fd4a01309c5491ff4dda69630` on `main`. The workflow was read as listed in `COVERAGE.md`. This file does not propose a patch. `PORT-PLAN.md` is the patch plan.

The package is a Pixi + Snakemake reproduction of the JCC paper "anneal: A Library for Global Search from Energy and Forces". Vendored anneal is a git-subrepo at `anneal/.gitrepo` commit `4e11d29b375fb31bbd50f9c396e9e3124e6075b2`. The hard-LJ production tree is an older commit `6fb8179920b439f28b524c14d1b2606c00b0f934`, reconstructed from `campaign_sources/` without a network fetch. Deposited provenance records Snakemake 9.22.0. `pixi.toml` asks for `snakemake-minimal >=8` and `snakemake-executor-plugin-slurm = "*"`.

## What already matches

**One entry Snakefile and a real DAG.** `workflow/Snakefile` is the auto-discovered file. `rule all` is first and names the paper artifacts: proofs, contracts, finite-precision experiments, CUTEst summary, SOTA tables, three figures, provenance, and `MANIFEST.txt`. Downstream rules consume declared files. `sota_combine` rejects an incomplete problem × method × seed matrix. `write_sota_table.py` emits CSV, Org, and TeX from that CSV. Figures are rule outputs. That is the right shape for the algebraic comparison, and it is the pattern the other families should copy.

**Local versus cluster split.** `localrules` keeps proofs, experiments, summaries, figures, and the manifest on the controller. `cutest_shard` and `sota_shard` are the Slurm jobs. Profiles exist for builder, terra-local, terra, and elja. Mail is not stored in the profile. The README tells the submitter to pass `slurm_extra` at submit time. That is what the profile docs ask for.

**Rerun and logs.** Cluster profiles set `rerun-incomplete: true`, `printshellcmds: true`, `latency-wait: 30`, and a job-name prefix. `restart-times: 1` is explicit. `slurm-keep-successful-logs: true` keeps the accounting trail.

**Vendored pin as a param.** `sota_shard` sets `params.vendor_pin` from `anneal/.gitrepo` and does not interpolate it into the shell. The param still enters the metadata record, so a subrepo commit invalidates shards. `workflow/tests/test_shard_vendor_pin.py` locks that. It looks unused. It is the rerun trigger. Do not delete it until a declared input file replaces it.

**Scientific seal, separate from Snakemake.** `workflow/jcc/artifact_integrity.py` is a closed-world SHA-256 check: malformed lines, duplicates, absolute paths, `..`, symlinks, missing files, and unlisted files all fail. Analyzers refuse an ensemble without `TERMINAL_OK`. `finalize_production.py` writes the directory seal only after reanalysis matches the deposited JSON. `package_campaign.py` and `package_production.py` build deterministic `tar.xz` archives (normalized ownership and timestamps). `results/` is gitignored. `results_split/` and `results_jcc/calibration/` are the committed, checksummed extracts. The README states that raw campaign evidence stays out of git and the archive is the deposit. That requirement is already the project's rule. It is not yet how the Snakemake jobs treat their outputs.

**Reference inputs.** `development/jcc/reference/` pins Cambridge Cluster Database coordinates with `SHA256SUMS` and says the held-out searches never read them. Calibration products (`results_jcc/calibration/lj{75,98,102,104}.json`) carry their own `SHA256SUMS`. The calibration `TERMINAL_OK` file is present and empty, which matches a marker rather than a payload.

**CI runs the workflow unit tests** under the locked Pixi env (`.github/workflows/verify.yml`).

**Outer Pixi env.** There is no Snakefile Pixi directive (`#3915` is open). Hashing `pixi.lock` in provenance is the correct stand-in.

## What does not match

### The JCC rules are a second workflow, and one of them cannot succeed

`workflow/jcc/campaign.smk` and `workflow/jcc/occupancy.smk` are not included by `workflow/Snakefile`. They are alternate entry points (`snakemake -s ...`). Their defaults, resources, and path roots are invisible to `rule all`, to lint of the main file, and to the CI dry-run that does not exist yet.

`campaign.smk` rule `ensemble` ends with `test -f "$ENSEMBLE_DIR/TERMINAL_OK"` and never creates `{output}` (the `.sealed` path). Snakemake treats a missing declared output as job failure after the shell exits 0. `occupancy.smk` does `mkdir` and `touch {output}` after the same test. The two files disagree, and the campaign file is the one that is wrong.

Both files `printf` the commit into `{TREE}/SOURCE_COMMIT` inside the shared source tree. Parallel jobs race. The comment at the top of `campaign.smk` says a rule that writes the commit from config is safer than a stale stamp. The write is still a single shared path.

Both default `TREE`, `OUT_ROOT`, and a Python interpreter to absolute paths under `$HOME` (`~/anneal-build`, `~/anneal-occ-brains`, `~/ljwork/jcc`, `~/rgpot/.pixi/...`, `~/anneal_repro`). The elja README names the login user those paths belong to. Another account, and terra, cannot run the file as written. Those directories are not declared outputs, so Snakemake will not checksum the traces. The seal file, if it were created, would be checksummed. The science would not.

`ensemble` hardcodes `slurm_partition="s-normal"`, `slurm_account="chem-ui"`, `runtime=2880`, `cpus_per_task=5`, `mem_mb=16000`. The elja profile's `set-resources` lists `occupancy_ensemble` and does not list `ensemble`. Profile overrides win for listed rules. Unlisted rules keep the Snakefile values. Site account and partition therefore live in the rule body, which the best-practices page forbids.

`occupancy_ensemble` sets `mem_mb: 0` in both the rule and the profile, with a comment that 0 suppresses `--mem`. That comment matches Slurm plugin 2.8.0. It is a footgun only if someone "corrects" it. The profile also sets `runtime: 5760` for every occupancy job, while the rule uses 2880 when `n=38` and 5760 otherwise. The profile wins. LJ38 occupancy jobs request 5760 minutes, not the rule's 2880.

### Main Snakefile

Config is read with `config.get` and `int(...)`. There is no `schema:` and no `snakemake.utils.validate`. `schema_version` is not present either. A typo in `sota_shards` becomes a parse exception or a silent default, depending on the key.

Shell commands interpolate config at parse time (`{SEEDS}`, `{BUDGET}`, `{SOTA_METHODS}`). That is normal Snakemake and it freezes the campaign, which is what a paper run wants. It also means a profile cannot override those values with `--set-resources`. Overrides belong in `--configfile`.

`rule manifest` is:

```
cd {RESULTS} && sha256sum $(find . -type f -not -name MANIFEST.txt | sort) > MANIFEST.txt
```

That hashes every file that happens to be under `results/`, not the declared outputs. `artifact_integrity.py` is stricter and is not what this rule uses. `results_split/MANIFEST.txt` is a curated copy, not this rule's output.

`rule contracts` runs `cargo test` and is not in `localrules`. On terra and elja it is a Slurm job. `rule proofs` is local. The split is unexplained.

No rule has `benchmark:`, `log:`, `conda:`, `container:`, `report:`, or `cache:`. No `module` or `use rule`. No wrapper. Helper logic is inline in the Snakefile (`anneal_vendor_pin`, `_maybe`) rather than `workflow/rules/common.smk`. Several rules use no wildcards, so the "same wildcards on log and output" rule is vacuously satisfied and there is still no log.

`params.cache` directories (`.cache-{shard}`) are created beside outputs and are not inputs or outputs. They survive a failed shard and are invisible to the manifest's declared file list, but the `find` manifest will hash them if they sit under `results/`.

### Profiles

| Profile | Executor | Jobs / cores | keep-going | Notes |
|---|---|---|---|---|
| `builder` | local | cores 32, jobs 16 | false | `rerun-incomplete`, `latency-wait` 30 |
| `terra-local` | local | cores 32, jobs 6 | true | memory-bound comment is right |
| `terra` | slurm | jobs 7 | true | partition `long`, default mem 4000, `sota_shard` runtime 1440 mem 5000 |
| `elja` | slurm | jobs 16 | true | partition `s-normal`, account `chem-ui`, default mem 8000; occupancy partition `48cpu_192mem`, `mem_mb: 0` |

Filename is `config.yaml`, which still loads. 9.19.0 prefers `profile.yaml`. Either is valid. Mixing them across profiles would be a footgun. They are consistent today.

`slurm-init-seconds-before-status: 5` (plugin default 40). `restart-times: 1` retries stochastic shards. `keep-going` disagrees with the builder. No `slurm-no-requeue`.

### Provenance

`workflow/scripts/write_provenance.py` writes a deterministic text record: source-tree digest, hashes of `pixi.toml`, `pixi.lock`, Cargo locks, `.gitrepo`, census CSVs, and package versions including `snakemake`. It ignores `.snakemake`, `results`, `target`, `.pixi`. It does not record `hw.json` (the file does not exist), Slurm job ids, benchmark JSONL, or the JCC seal hashes. `platform.platform()` puts the node name in the record. A deposited `PROVENANCE.txt` therefore names the machine that wrote it. Hardware for a paper belongs in `hw.json` without that name.

The JCC analyzers keep their own causal clock (commit, seed block, budget, catalog settings) inside the paired JSON. That clock is not a Snakemake metadata record. Both should exist. They are not connected.

### Tests and CI

`workflow/tests` locks combiner completeness, vendor pin, artifact integrity, calibration, packaging, and the hard-LJ and mol/slab analyzers. CI runs those tests and does not run `snakemake --lint`, Snakefmt, or a dry-run. A broken `campaign.smk` (missing `{output}`) is invisible to CI because that file is never parsed.

`aiida_campaign.py` is a second provenance path (AiiDA shell jobs). It checks `TERMINAL_OK` and is not a Snakemake rule. A later agent should not merge it into the DAG by shelling out to AiiDA from a rule without an explicit decision. The Snakemake port is the path this plan follows.

### Paper systems present in the tree, and absent

Present as code a rule can call:

- LJ: `anneal/examples/lj_cluster_search.rs`, `cluster_bench.rs` (`lj`), occupancy pilot, `analyze_hard_lj.py` references for lj38, lj75, lj98, lj102, lj104. `cluster_bench.rs` also has lj13 and lj55.
- Morse: `PairKind::Morse` in `anneal/src/potentials.rs`. `cluster_bench.rs` accepts `morse:RHO` and publishes references for rho 6, 10, and 14 at N = 38, 55, 75 (the match key is `round(rho*2)`).
- Molecular: `anneal/examples/molecular_cluster.rs`. Analyzer targets h2o2, h2o4, h2o6, cuh2 with fixed energies.
- Surfaces: `anneal/examples/slab_adsorption.rs`.
- CSA: `anneal_core::methods::csa_cluster`, used by the LJ examples.
- Parallel tempering: `anneal/src/methods/parallel_tempering.rs`, used by the portfolio.
- Minima hopping: `anneal/src/methods/minima_hopping.rs` (library, not a separate example binary in `anneal/examples/`).
- Wales–Doye basin hopping: `anneal/experiments/reference/wales_doye_bh.py`.
- CUTEst method list in `config/config.yaml`: portfolio, portfolio_legacy, hybrid_de, basinhopping, dual_annealing, diff_evol, cma_es, cma_es_ipop, bobyqa, turbo, ngopt, classical, dmc_pop.

Not in the vendored tree (searched; no driver, no potential):

- CREST as a comparison binary and reference geometries.
- GOFEE.
- GMIN, BCGA, and a named PA binary.
- Sutton-Chen, Si, Pt, or Au potentials. `PairKind` is Lennard-Jones or Morse only.

The port plan still specifies rules for the missing families. Those rules fail closed until a binary and a reference file exist. They do not invent a successful dry output.

## Severity for the porter

Fix before any new family is added, because the new rules will copy these files:

1. Create the declared seal output (`campaign.smk`).
2. Stop writing a shared `SOURCE_COMMIT`.
3. Remove `$HOME` defaults. Require `out_root` and the source tree in config.
4. Move partition, account, and memory into `set-resources`.
5. Point the manifest at declared files and `artifact_integrity.py`.
6. Pin Snakemake to `>=9.20,<10`.
7. Add a schema and a lint/dry-run CI step.
8. Include the JCC modules from `workflow/Snakefile` or delete the second entry point after the move. Do not maintain both.
