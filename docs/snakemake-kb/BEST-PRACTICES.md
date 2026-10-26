# How a Snakemake maintainer would structure this campaign

This is the subset of Snakemake's own rules (`docs/snakefiles/best_practices.rst`, `docs/snakefiles/deployment.rst`, the workflow template `v1.3.0`, and the catalog metadata) that applies to a stochastic scientific benchmark. It is not a copy of a bioinformatics template. Wrappers and per-rule Conda envs are the wrong tool when the executable is a vendored Rust tree and the environment is a locked Pixi solve. The maintainer rules that do apply are: one Snakefile, included rule modules, schemas, profiles for site resources, declared outputs, logs and benchmarks with the same wildcards as those outputs, lint in CI, and a report only for the files a reader opens.

## Layout

```
workflow/Snakefile                 # rule all, includes, configfile, validate
workflow/rules/common.smk          # path helpers, no lambdas that close over HOME
workflow/rules/proofs.smk
workflow/rules/cutest.smk          # existing cutest_* and sota_* rules
workflow/rules/lj.smk
workflow/rules/morse.smk
workflow/rules/molecular.smk
workflow/rules/surfaces.smk
workflow/rules/competitors.smk
workflow/rules/ablations.smk
workflow/rules/paper.smk           # tables and figures from sealed manifests
workflow/schemas/config.schema.yaml
workflow/scripts/                  # existing Python, plus hw.json and zstd helpers
config/config.yaml                 # experiment metadata: systems, seeds, budgets, references
config/smoke.yaml
profiles/builder/config.yaml
profiles/terra/config.yaml
profiles/terra-local/config.yaml
profiles/elja/config.yaml
profiles/README.md
```

`workflow/Snakefile` stays the auto-discovered entry. Included files use `.smk`. The first rule is `all`. Named targets (`lj`, `morse`, `paper`) sit beside it and have no wildcards, so `snakemake morse` selects them.

Site partitions, accounts, and mail addresses stay in profiles or in a submit-time `--set-resources`. They are not experiment metadata. The best-practices page is explicit: config files are not for threads, resources, or output folders. Output roots that differ per machine belong in the profile (`--directory`, or a profile `config` overlay) and are required keys. A missing root is a parse error. A default of `$HOME/...` is a hidden machine dependency.

## One job, one directory, one seal

A scientific job declares:

- `output` of the small files Snakemake must see: the seal (`.sealed` or `TERMINAL_OK`), `SHA256SUMS`, `hw.json`, and the benchmark JSONL. These are the files a later rule names as inputs.
- `params` for every value that should invalidate the job: anneal commit, seed, budget, mechanism, system id, reference energy. Concrete values, not lambdas that close over a global the metadata record will drop.
- `log` with the same wildcards as the output.
- `benchmark` as a `.jsonl` path with the same wildcards. Extended benchmark (`--benchmark-extended`) so the record contains wildcards, params, threads, and resources.
- `resources` left at scientific sizes only when they are properties of the problem (a 48-task occupancy job). Partition, account, and the default memory belong in the profile.

The shell writes raw traces under a configured `out_root` that is outside the git work tree or gitignored. The last steps of a successful shell, or a following local rule, are:

1. Compress the raw directory with `zstd` (one archive per job, deterministic: stable file order, no uid, no hostname in the archive).
2. Write `SHA256SUMS` for the archive and for the uncompressed file list. Reuse `workflow/jcc/artifact_integrity.py` (reject symlinks, `..`, duplicates, missing and unlisted files).
3. Write `hw.json` (see `PORT-PLAN.md` for the fields).
4. Write `TERMINAL_OK` only after the checksums verify.
5. Touch the Snakemake output seal last.

Snakemake then hashes the small outputs through its own metadata. Git commits the seals, the checksum files, `hw.json`, the benchmark JSONL, and the generated tables. Git does not commit the zstd blobs.

`cache:` is not set. Stochastic search plus between-workflow cache is both a hard error when `benchmark:` is present and scientifically wrong when it is not.

`restart-times` is 0 unless the shell deletes its output directory before doing any work. A retry that appends to a partial trace seals a mixture of two attempts.

## Profiles for terra and elja

Both clusters are shared-filesystem Slurm. The plugin's `implies_no_shared_fs` is false. Do not enable source deployment.

```
executor: slurm
rerun-incomplete: true
printshellcmds: true
latency-wait: 30
slurm-no-requeue: true          # only if restart-times > 0
```

Resource names are `slurm_partition`, `slurm_account`, `runtime` (minutes), `mem_mb`, `cpus_per_task`, `nodes`, `tasks`. `mem_mb: 0` omits `--mem` (see `FOOTGUNS.md`). Use that only on the occupancy rule, and comment it.

`set-resources` names every cluster rule: `cutest_shard`, `sota_shard`, `ensemble`, `occupancy_ensemble`, and each new benchmark rule. A rule absent from the map silently keeps whatever the Snakefile hardcoded.

`cores` is set on the local profiles (`builder`, `terra-local`) because 9.2.0 requires it. Slurm profiles set `jobs` and do not set `cores`.

`keep-going` is the same on every profile, or the paper target checks completeness itself. Today the builder stops and the clusters continue.

Mail stays a submit-time overlay, as the README already shows. Do not commit an address.

`slurm-keep-successful-logs: true` is reasonable while a campaign is young and unbounded after that. Prefer a log path under the job directory that the seal hashes, and then the Slurm logdir can be discarded.

`slurm-init-seconds-before-status: 5` is a site choice. The plugin default is 40. Either is correct. Record the choice in the profile comment so a job that disappears for 40 seconds is not a mystery.

## Config schema

`workflow/schemas/config.schema.yaml` is JSON Schema draft 2020-12. `workflow/rules/common.smk` calls `snakemake.utils.validate(config, schema="../schemas/config.schema.yaml")`.

Required keys: `anneal_commit` (full hex), `results_dir`, `out_root`, `systems` for each enabled family, `seeds`, `budget`, `references` (energy and the path of any coordinate file). Integer fields are integers in YAML, not strings. Do not pass those lists through `--config` (`#2099`).

`schema_version` inside `config.yaml` does not replace this. Snakemake does not read it.

Smoke config is a second file that validates against the same schema, with smaller seeds and budgets. `snakemake --configfile config/smoke.yaml -n` is the CI dry-run.

## Software environment

There is no Pixi directive (`#3915` open). The honest pattern is:

- One Pixi lock for the campaign, hashed by the provenance rule (`pixi.lock` is already in `PINNED_FILES`).
- `snakemake-minimal` pinned to `>=9.20,<10` and `snakemake-executor-plugin-slurm` pinned to the 2.8 line that matches executor-plugins 9.x, not `*`.
- No per-rule `conda:` that would build a second, unpinned env.
- A comment in the Snakefile that points at the best-practices page and says why per-rule conda is intentionally absent: the binary is built from the vendored tree by `pixi run build-anneal`, and the solve is the lockfile.

If a competitor binary (GMIN, CREST, BCGA) cannot live in that lock, give that rule its own `conda:` or `container:` file under `workflow/envs/` with pinned versions, and record the env hash. Do not call an ambient module.

## Provenance, two layers

Snakemake metadata (`.snakemake`, format 7) answers "does this output match this code, these params, and these inputs". Keep it. It is not deposited.

Deposited provenance is `write_provenance.py` plus per-job `hw.json`:

- Source-tree digest of the vendored anneal and `workflow/`, as today.
- `pixi.lock`, `Cargo.lock`, `.gitrepo`, config hash.
- Package versions, including the pinned Snakemake.
- Benchmark JSONL hash and `hw.json` hash.
- No node name. `platform.platform()` includes one. Record kernel release and machine arch from `uname` fields that are not the nodename, or omit the platform line and keep CPU model inside `hw.json`.

`ancient()` is appropriate for Cambridge Cluster Database point files and other published references that must not rerun the search when their mtime changes. Their bytes are already pinned by `development/jcc/reference/SHA256SUMS`. Declare them as inputs so the metadata records the checksum (they are small). `#4166` reports that an ancient-only link can leave a downstream job out of the DAG when that job's own output is missing. If a dry-run skips a cell whose seal is absent, run once more. `#4338` is the reported recheck and was not confirmed in checkout `1c67a66`.

## Paper outputs

Tables and figures are rules. Their inputs are sealed manifests and the CSV the combiner already checks (complete problem × method × seed, no duplicates, no extras). They do not read a directory with `find`. They do not shell out to a plotter that writes beside the repo and then gets copied in, unless the copy destination is the declared output and the scratch is `temp()` or a `params` directory inside `results/`.

`report:` captions under `workflow/report/` are optional and only for those table and figure files. `snakemake --report` is then a reader view. The scientific seal stays `TERMINAL_OK` plus `SHA256SUMS`.

## CI

The template and the best-practices page both want lint and a dry-run on every commit, not only unit tests.

- `snakemake --lint` (workflow/Snakefile present).
- `snakemake -n --profile profiles/builder --configfile config/smoke.yaml` so the graph, the schema, and the local profile parse.
- `pytest workflow/tests`, as now.
- Snakefmt on `workflow/**/*.smk`.

A dry-run does not execute `onstart`. Do not put campaign setup there.

## What not to import from the bioinformatics template

- Wrappers. None of these rules are a shared bio/geo/phys tool. A wrapper is worth writing only if a second workflow runs the same anneal example.
- `cache: true` on search rules.
- Checkpoints for a matrix that is known from the config.
- Group jobs across systems that have different walltimes.
- `shell.prefix` or `shell.executable`.
- A central `outdir` string concatenated inside shells. Wildcard outputs, with the external raw root passed as one `params.out_root` value.
- Module imports of the JCC snakefiles until their default-target and `$HOME` behaviour is fixed. Include them as rule modules that do not define a second default, or keep them as `-s` entry points and say so in the README. One entry point is the maintainer default. Two `-s` files are how the seal bug and the resource duplication survived.
