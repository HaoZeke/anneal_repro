# Snakemake code digest

Checkout: `snakemake/snakemake` `1c67a66cbe14bbb91fa54c960c4e26d8de2b171f` (2026-10-19, `perf: correctly propagate inventory instruction in recursive DAG construction (#4342)`). Package version in that tree is **9.27.0** (`pyproject.toml`; changelog tag `9.27.0` is 2026-09-11, so `main` is ahead of the tag). Python sources under `src/` are the behaviour this note describes. Plugin and wrapper checkouts are named in `COVERAGE.md`.

Paths below are relative to that snakemake checkout unless a plugin repository is named.

## 1. Process and API

`src/snakemake/api.py` is the supported entry. The old `snakemake()` function is gone. `SnakemakeApi` builds a workflow; `WorkflowApi` registers the Snakefile; `DAGApi.execute_workflow` runs it.

`keep_logger` is deprecated and scheduled for removal in v10 (`FutureWarning`). Logging plugins arrived in 9.0.0 (`#3107`). Custom loggers are `OutputSettings.log_handler_settings` or `--logger`, not a logger object passed the old way.

`Workflow.execute` (`workflow.py`):

- A dry-run does not call `onstart`, `onsuccess`, or `onerror`.
- An empty DAG returns `None` after environment cache/deploy and scheduler construction. Hooks do not run.
- A real failure calls `onerror` and then raises `WorkflowError`.
- `info_header` mints a new workflow id every time it is accessed. Do not treat that string as a stable run id.
- `finished()` writes metadata only in `ExecMode.DEFAULT` or under `immediate_submit`. `keep_metadata` false skips the record.

`configfile` with `replace_workflow_config` replaces `config` with `{}` and then reapplies the CLI overwrite. The first rule becomes the default target. `include` restores the previous default unless `overwrite_default_target` is set. `localrules` does not rewrite module names. `ruleorder` does. `is_local` is true for every rule when the executor is local. Group jobs are inactive under the local executor.

## 2. Rules, wildcards, scripts

`rules.py` stores the directive block. Threads are not a resource name in the resource map. They are evaluated as `resources["_cores"]`, default 1, then constrained by `max_threads` and the global `_cores` pool. A non-int raises `WorkflowError`. `_nodes` is forced to 1 unless the job sets `nodes`.

`benchmark:` wildcards must be inferable from the output files. The same constraint applies to `log:`.

`script:` and `notebook:` rerun via mtime, not via the code-hash field. The persistence `code` field is the shell command or the `run:` source. A `run:` job contributes no code bytes to the between-workflow cache hash.

`shell` benchmarking wraps `proc.wait()` in `benchmarked()`. The iterable path (`shell(..., iterable=True)`) returns before that block, so it is not benchmarked. Docs say reliable benchmarks are for `shell`, `script`, and `wrapper`. Inside `run:`, pass `shell(..., bench_record=bench_record)`.

Python script preambles pickle a `Snakemake` object with protocol 4 so older interpreters can read it. `resources["shell_exec"]` becomes `shell.executable(...)`.

`cache:` values (`caching/rule.py`):

| Value | Flag |
|---|---|
| `true` or `"all"` | `CacheFlag.output` |
| `"omit-software"` | `output` and `omit_software` |
| `"hash-omit-software"` | `omit_software` only; `check()` does not store or fetch |
| `"omit-storage-content"` / `"hash-omit-storage-content"` | analogous for storage content |

`--cache RULE...` ORs `CacheFlag.output` only when `rule.cache` is already truthy. Naming a rule that has no `cache:` directive does not turn caching on.

A rule cannot set between-workflow caching and `benchmark:` together. `caching/rule.py` raises `WorkflowError`: a cache hit has no runtime to write (`#2335`, 7.30.2).

## 3. Resources

`resources.py` `Resources.DEFAULTS`:

```
full:
  mem:    min(max(2*input.size_mb, 1000), 8000)
  disk:   max(2*input.size_mb, 1000) if input else 50000
  tmpdir: system_tmpdir
bare:
  tmpdir: system_tmpdir
```

Human-friendly parsing applies only to the bare names `mem`, `disk`, and `runtime`. A decimal string stays an integer (`runtime: "90"` is 90 minutes). A non-decimal runtime becomes `max(round(seconds/60), 1)` minutes. A non-decimal size becomes `max(ceil(bytes/1e6), 1)` decimal megabytes (`1e6`, not `1024**2`). `"0s"` and `"0 MB"` become 1. The integer `"0"` stays 0.

`mem` and `mem_mb` together raise `ResourceDuplicationError`. The standardized stored name is `mem_mb` / `disk_mb`.

`ResourceScopes.defaults`: `mem_mb` local, `disk_mb` local, `runtime` excluded. Excluded resources are not submitted as generic cluster resource constraints. The Slurm plugin reads `runtime` and `mem_mb` itself.

A docstring that says runtime converts to hours is wrong. The stored unit is minutes. CLI and profile runtime overrides are minutes, not seconds, after `#4053` (9.20.0). Before that fix they were misread as seconds.

Profile `set-resources` overrides rule resources (Snakemake 8+). CLI `--set-resources` is keyed by the rule name after module modification.

Default resources mode `"full"` is what a profile gets unless it sets `default-resources` or `--default-resources bare`. Setting `mem_mb` in `default-resources` replaces the expression default for that name.

## 4. Benchmark records

`benchmark.py`:

- `BENCHMARK_INTERVAL = 30` seconds.
- `BENCHMARK_INTERVAL_SHORT = 0.5` seconds, used until the first full interval.

TSV columns, in order: `s`, `h:m:s`, `max_rss`, `max_vms`, `max_uss`, `max_pss`, `io_in`, `io_out`, `mean_load`, `cpu_time`. RSS/VMS/USS/PSS are MiB. `io_in` / `io_out` are bytes. `mean_load` is CPU time divided by wall `s`. `cpu_time` is user plus system seconds.

`--benchmark-extended` appends: `jobid`, `rule_name`, `wildcards`, `params`, `threads`, `cpu_usage`, `resources`, `input_size_mb`.

`write_benchmark_records` writes JSONL if and only if the path endswith `.jsonl`. Every other extension is TSV. Repeats (`benchmark` of a `repeat()`) are extra lines.

A cache hit cannot fill a benchmark file. That is why the combination is a hard error, not a warning.

9.24.0 fixed a leaked benchmark monitor thread (`#4259`) and the warning when a process exits before it can be sampled (`#4260`).

## 5. Between-workflow cache

`SNAKEMAKE_OUTPUT_CACHE` must be set for both the local backend and storage backends. Storage still calls `super()`. If the variable is unset, 8.28.0 (`#3270`) warns and leaves the cache as `None` instead of failing.

Provenance hash version string is `"0.1"` (`caching/hash.py` `__version__`). The hash covers code (shell or `run:` source; not script or notebook text), params, input contents, and the software env unless `omit_software` is set.

Named multi-output caching works since 9.20.0 (`#4151`). 8.29.0 (`#3314`) stores the file extension, so a hit cannot return a different format, and some old cache keys miss.

The local cache directory is created world-writable (`0o777` directories, `0o666` files) and symlinks outputs back into the workdir. Do not point it at a trust boundary.

`storage` `exists()` returns only the first object when several are queried together. Do not use that boolean as a per-file inventory.

Stochastic search outputs must not be cached. A cache hit would replay another seed's geometry and skip the benchmark.

## 6. Checkpoints

`checkpoints.py`: `Checkpoint.get` raises `IncompleteCheckpointException` until `created_output` covers the expanded outputs. The target it waits on is `output[0]` only. Downstream rules that read a later output of the same checkpoint are not what the exception tracks.

Temp deletion is deferred while checkpoint jobs remain. `--allowed-rules` plus any checkpoint keeps all rules in the DAG and filters `needrun`. `immediate_submit` plus checkpoints is a `WorkflowError`. `until` / `omit-from` are re-evaluated after checkpoint updates (9.13.0, `#3773`). `checkpoints.get()` expands wildcard lists as a Cartesian product, the same way `expand()` does (`#3562`). From 9.21.1 a missing checkpoint job leaves a downstream file that already exists (`#4124`). 9.20.0 is before that change, and the pin includes it.

Checkpoints are the wrong tool for a fixed benchmark matrix (system × method × seed). The matrix is known at parse time. Use wildcards or `Paramspace`.

## 7. Persistence and rerun triggers

`persistence/__init__.py`: `RECORD_FORMAT_VERSION = 7`.

Rerun triggers: `CODE`, `PARAMS`, `INPUT`, `SOFTWARE_ENV`. Checksums are compared for files up to `max_checksum_file_size`. That threshold moved from 10 KB to 1 MB in 8.28.0 (`#3267`).

Metadata older than version 7 warns and is not itself a rerun trigger (8.28.0, `#3259`). `params_changed` applies only for records with version `>= 6`, and it is the set difference of serialized `non_derived_params`.

Script and notebook mtime triggers a rerun even when no metadata record exists.

Default backend is sqlite `metadata.db`. A file backend stores JSON under `.snakemake`. 9.17.0 (`#4012`) allows either. 9.21.0 (`#4152`) changes sqlite PRAGMAs when the metadata directory is on a network filesystem. On terra and elja, put `.snakemake` on the shared filesystem the jobs can see, and expect the network-FS pragmas. The record has a `software` JSON column. Startup calls `create_all()` and does not add columns to an existing file. An older 9.x `metadata.db` fails with `no such column: snakemake_metadata.software` (`#4359`, `#4355`). Delete `.snakemake` when moving onto this tree.

`params:` values that are derived callables are not all stored. Put commit, seed, budget, and mechanism in `params` as concrete values if they must invalidate the job. An unused `params` entry still enters the metadata record. `sota_shard`'s `vendor_pin` uses that on purpose.

## 8. Software deployment

8.0.0 removed in-tree executors and remote providers (`#2305` for executor plugins). `--use-conda` and `--use-singularity` are deprecated names for `--software-deployment-method conda|apptainer`.

Mamba is deprecated as of 8.20.6 (`#3121`). Conda deployment wants conda `>24.7.1`.

`container(None)` blocks inheritance of a global container. A rule with no container directive inherits the global one.

The template engine refuses `conda`, `container`, `envmodules`, and `software` directives inside templates.

Pixi in the 9.x changelog is Snakemake's own packaging (`#3369`), not a Snakefile directive. `#3915` (`feat: support pixi envs`) is still open. An outer Pixi environment that invokes `snakemake` is the supported way to pin this stack.

## 9. Profiles

8.0.0 versioned profiles: `config.v8+.yaml`, falling back to `config.yaml` (`#2498`).

9.19.0 (`#4087`): the default filename is `profile.yaml`, and a YAML file may be passed instead of a directory. `config.yaml` still loads.

9.17.3 (`#4119`): digit-only profile values stay strings. Do not rely on YAML to turn an account id into an int and then back into the same text. The Slurm plugin `str()`s numeric accounts, but a leading-zero account would already have been corrupted by YAML.

9.2.0 (`#3531`): `--cores` is required again for local execution. A profile may set `cores:`. Remote execution asks for `--jobs` when neither is set. `#308` (open) is the original complaint that a mandatory `--cores` breaks old wrappers. The 9.2.0 fix restored the complaint after an accidental period when it was dropped. A profile that sets `cores` satisfies local runs. A Slurm profile sets `jobs` and `executor: slurm` and does not need `cores`.

`default-resources` and `set-resources` are profile keys. `set-resources` is per rule name. Executor settings are hyphenated (`slurm-init-seconds-before-status`). Resource names use underscores (`slurm_partition`, `mem_mb`).

## 10. DAG, IO, temp, groups

`dag.py` builds jobs, applies checkpoint incompleteness, and decides `needrun` from persistence. `#4342` (the checkout commit) fixes inventory propagation during recursive DAG construction. Storage inputs are retrieved immediately before scheduling, not before the whole workflow (9.14.0, `#3850`).

Before a job runs, `Job.remove_existing_output` (`jobs.py`) deletes every output that is not flagged `update`, and every log. `remove_non_empty_dir=False`, so a non-empty directory that is not `directory()` stays. A seal that already exists is removed at job start and has to be rewritten as the last step. A raw trace that is not a declared output is not removed by this function. The changelog entry is 3.8.0; the function is still there in 9.27.

Temp files: flagged outputs are deleted when no longer needed. `--notemp` keeps them on the main process. `tests/test_remote_temp_cleanup.py` locks the remote case: under `remote_exec`, an empty `unneeded_temp_files` set treats every temp file as still needed, and `subprocess_exec` never cleans them. The temp flag lives on the output object. An equal path stored as an input in `_dependencies` does not carry it, and the cleanup intersection has to keep the output object. `#4362` (open) says `--notemp` is ignored for remote group jobs, a regression reported against 9.11.4. Group jobs are inactive on the local executor, so this bites only a remote group. Do not group the long cluster benchmarks.

`tests/test_dag_storage_sanitize.py` locks `DAG.sanitize_local_storage_copies`. An unfinished job's local storage copy is deleted because this run will recreate it. The copy is kept when that job is in `_running`, and when a running group contains the job. A different running group does not protect it. This is the 9.26.0 behaviour (`#4284`, `#4285`).

`ancient` ignores mtime. `protected` refuses overwrite. `update` / `before_update` are IO flags, not rerun triggers by themselves. `#4166` reports that `ancient()` stopped the need-run walk, so a job downstream of a rerun and linked only through an ancient input stayed out of the DAG when its own output was missing. `#4338` is reported to recheck those jobs. Checkout `1c67a66` still returns early in `dag.py` when every file on that link is ancient.

9.22.0 (`#4108`) adds `temp` to the default pathvars. 9.12.0 (`#3760`) introduced pathvars. Defining pathvars in the config file is documented as discouraged.

9.11.9 (`#3769`) raised `WorkflowError` on an empty file path. 9.13.5 (`#3810`) reverted that. Empty unused inputs are allowed again.

## 11. Reports and provenance inside Snakemake

The built-in report is an HTML/zip produced by `snakemake --report`. Rules opt in with a `report` caption (rst) and category/label. That report is not the same thing as a scientific `PROVENANCE.txt`. `--stats` is not a flag in this checkout (`#3523`).

Snakemake provenance for reruns is the metadata record (code, params, input checksums, software env). The report embeds software env and rule provenance for annotated outputs. It does not record Slurm job ids, CPU model, or a closed-world hash of a raw trace tree.

`workflow.py` dry-run provenance logs are separate from `finished()` metadata.

## 12. Executor, storage, report, and common interfaces

| Repository | SHA | Version | Notes |
|---|---|---|---|
| `snakemake-interface-common` | `92e5024be3d2f1b322f425f8036dbb4876f1d624` | 1.24.0 | Registry, settings, `WorkflowError` / `ApiError` |
| `snakemake-interface-executor-plugins` | `05712ed6f1932522a616e16b504040a423404c0e` | 9.4.0 | Python `>=3.11` |
| `snakemake-interface-storage-plugins` | `042c6accc0a1c7afe9d450994074248d1c306ee8` | 4.4.1 | Python `>=3.10` |
| `snakemake-interface-report-plugins` | `12ce5cbbf0b5a5b6daad9a610191432e4e5fa5de` | 2.0.1 | Python `^3.11` |
| `snakemake-executor-plugin-slurm` | `8c2af56eb7dd1e0b78866691d6981f1d8327e0db` | 2.8.0 | Depends on executor-plugins `>=9.4,<10` and common `>=1.23,<2` |

Executor plugin contract, short form:

- Registry module attributes name the plugin and its settings class.
- `Executor` submits jobs, reports status, and cancels.
- `format_job_exec` is the command the remote side runs. Inner jobs of a group use a jobstep executor when the plugin provides one.
- Resource names the plugin reads are whatever `submit` looks up on `job.resources`. The interface does not translate `mem` into `mem_mb`. Snakemake's resource normalizer does that before the plugin sees the job.
- `implies_no_shared_fs` and `job_deploy_sources` tell the core whether to upload sources. The Slurm plugin sets both false: terra and elja are shared-filesystem clusters.
- Settings schemas are hyphenated CLI/profile keys. Resources stay underscore names.

Storage plugin contract, short form:

- A provider owns query parsing, inventory, and object retrieval.
- `exists` semantics are easy to get wrong (first object only in the core cache path).
- Directory objects and local copies have separate lifetimes. 9.26.0 (`#4284`, `#4285`) stopped deleting local copies of running jobs and fixed a spurious rerun that hashed the wrong copy.
- Access patterns `sequential`, `random`, `multi` exist since 9.1.0 (`#3459`).

Report plugins render records. The stock HTML report does not require a third-party report plugin. Do not invent one for paper tables. Generate the tables as rule outputs.

## 13. Slurm plugin 2.8.0

`submit_string.py` (this SHA):

```
if job.resources.get("runtime"):
    call += f" -t {safe_quote(job.resources.runtime)}"
...
if job.resources.get("mem_mb_per_cpu"):
    call += f" --mem-per-cpu {job.resources.mem_mb_per_cpu}"
elif job.resources.get("mem_mb"):
    call += f" --mem {job.resources.mem_mb}"
```

Both checks are truthiness tests. `runtime: 0` omits `-t`. `mem_mb: 0` omits `--mem`. That is the behaviour `occupancy.smk` depends on when it sets `mem_mb: 0` so the 48-task allocation is not given an explicit memory flag. A later "cleanup" that sets `mem_mb` to a positive default, or that changes the plugin to emit `--mem 0`, changes the submission.

`runtime` is not reparsed inside the plugin. It is already integer minutes. The string `"6d"` would be sent literally and rejected by `sbatch`.

Missing `runtime`, or missing both memory fields, warns. It does not fail the submit.

Other behaviour at 2.8.0:

- `executor: slurm`.
- `slurm_partition`, `slurm_account`, `runtime`, `mem_mb`, `nodes`, `tasks`, `cpus_per_task` are resources.
- Constraint is `constraint`, not `slurm_constraint`. QoS is `qos` or the profile key `slurm-qos`. Setting both emits `--qos` twice.
- GPU is `gpu` / `gpu_model`.
- Account: only the first of a comma-separated list is submitted. Numeric YAML accounts are `str()`'d.
- `slurm-no-requeue` must be set if retries should grow `runtime` or `mem_mb` with `job.attempt`. The plugin does not read `job.attempt` to do that itself. Without `slurm-no-requeue`, Slurm may requeue the same script and the Snakemake retry may also fire.
- `slurm-no-account` is declared and never read.
- `slurm-init-seconds-before-status` default is 40. A profile value of 5 polls earlier.
- `slurm-keep-successful-logs` default is false. `true` also disables age-based log cleanup.
- Array jobs inherit the first job's resources. On top of that, `apply_mem_fudge` (`submit_string.py`) adds megabytes to `--mem` or `--mem-per-cpu` so the jobstep can hold the base64 array payload (about three times the payload size, at least 1 MB). If neither flag is in the command, it appends `--mem`. `mem_mb: 0` omits `--mem`, so an array of those jobs receives a small `--mem` and the omitted-flag behaviour is gone. The profile key is `slurm-disable-memory-fudge: true` (`--slurm-disable-memory-fudge`). The fudge runs only on the array submit path. A single `sbatch` of `occupancy_ensemble` still omits `--mem`. Do not submit that rule as an array.
- Inner group jobs use `--executor slurm-jobstep --jobs 1`.
- 2.8.0 added `slurm-no-requeue` and the fudge switch. 2.6.0 added job arrays. 2.6.1 stringifies an integer `slurm_account` that YAML produced. 2.0.0 is the breaking dynamic partition selection. The plugin changelog (862 lines) does not name terra or elja. The lockfile's test environment resolves Snakemake 9.23.1, not 9.27.0. CI is ruff format, ruff lint, and pytest via pixi, with a local Slurm action and MySQL.
- There is no `profiles/` directory in the plugin. Examples live in `docs/further.md`.
- Status uses `squeue` and `sacct`, with backoff. `scontrol` is not the status backend.

## 14. Wrappers and the workflow catalog

Wrappers repository `8e1e0e48e42f9f8a57ee49929bfc37ce68a3071f` (release 9.19.3). This digest covers structure and conventions, not every wrapper.

- Disciplines: `bio`, `geo`, `phys`, `utils`. Meta-wrappers live under `meta/<discipline>/`.
- An ordinary wrapper needs `meta.yaml`, `environment.yaml`, `environment.linux-64.pin.txt`, `wrapper.py` or `wrapper.R`, `test/Snakefile`, and an entry in `test_wrappers.py`.
- Channels, in order: `conda-forge`, `bioconda`, `nodefaults`. Pin with `snakedeploy pin-conda-envs`.
- The contributing guide mentions `environment.*.pin.yaml`. This checkout has zero such files and uses `.pin.txt`.
- Meta-wrapper Snakefile name is `meta_wrapper.smk` (9.13.0, `#3785`).
- Default wrapper prefix is `https://github.com/snakemake/snakemake-wrappers/raw/`. A version-like ref becomes a GithubFile tag. The regex is unanchored.

Template `snakemake-workflows/snakemake-workflow-template` tag `v1.3.0` (`28ddb974333d1239038c9599c9a4ef8cfc27c704`). Catalog `snakemake/snakemake-workflow-catalog` `a0b317d233e579d8da56f3c7757ea34d7905dcfb`. Standards text `snakemake-workflows/docs` `aa23562353be8971cb5983cebbaf92ad54462867` (a short README; the template and catalog docs are the real standard).

Template layout that a maintainer-quality workflow is expected to approach:

```
workflow/Snakefile
workflow/rules/*.smk
workflow/envs/*.yaml
workflow/scripts/
workflow/schemas/*.schema.yaml
config/config.yaml
profiles/README.md
.snakemake-workflow-catalog.yml
.github/workflows/
```

The template validates config and the sample sheet with `snakemake.utils.validate` against JSON Schema. Rules that call foreign tools use `conda:` or a wrapper URL with a pinned ref (`wrapper: "v7.6.0/bio/fastqc"`). Catalog metadata lists `software-stack-deployment` booleans for conda, apptainer, and report. `profiles/default/config.yaml` is the auto profile; the template itself ships only `profiles/README.md` and tells authors to put site-specific resources in named profiles, preferring rule-level resources that users override.

Catalog `data.json` has 6565 repository records. They were not read entry by entry. One standardized record, the template itself, was inspected. Inclusion requires the layout, the catalog YAML, and CI that runs the test config.

## 15. Behaviour tests lock in

`tests/` at this checkout: the feature catalogue in `COVERAGE.md` is taken from all 500 Snakefiles plus the harness modules listed there. Points a porter will hit:

- `run()` copies the case to a temp dir, requires a Snakefile, and by default compares `expected-results/` by MD5.
- Wildcard constraints, `ruleorder`, and module-scoped `wildcard_constraints` are all tested. A `use rule` that only overrides `output` still inherits params (`test_github_issue929`).
- `unpack()` is rejected inside `params`.
- Duplicate output patterns in one rule fail.
- Human-friendly resources and the inferred `*_mib` versus `*_mb` conversion are tested, including the decimal-megabyte convention.
- Benchmark TSV columns and the JSONL extension switch are tested. A vanished child process does not by itself mark the benchmark failed (`test_benchmark_process_gone`). The benchmark scripts themselves only sleep and write stderr.
- Conda, apptainer/singularity, `software:`, storage, and scripts have dedicated suites. None of the 86 Python files mentions Pixi.
- `#2099` (config integer lists becoming strings) is still open. Tests do not treat `--config` lists as a typed schema. Validate in a schema after parsing, and do not pass integer arrays only through `--config` strings if a schema requires integers.
- A script's `__real_file__` lives under `.snakemake/scripts`. Imports still see the original tree, including relative imports (`test_issue916`, `test_github_issue_14`, `test_github_issue4003`). A `TYPE_CHECKING` import of `snakemake` from `snakemake.iocontainers` must not be what provides the injected object (`#4116`).
- `notebook:` accepts a `pathlib.Path` (`test_jupyter_notebook_pathlike.py`).
- Numpy arrays, pandas frames, and polars frames survive as `params` into a script (`test_params_pickling`). Paramspace values arrive as numpy scalars and need `.item()` before JSON.
- `snakemake.resources.mem_mb` inside a script is the integer resource (`test_handover` expects 20).
- String resources such as `gpu_model` arrive in cluster job properties unchanged (`test_string_resources`).
- `OutputIndex` and `PrefixLookup` are case-sensitive literal prefix and suffix sets. An empty pattern matches every name. A longer prefix does not hide a shorter one.
- Cluster tests in this tree are fake `qsub` programs. `test_github_issue1158` fails the wrapper if the jobscript's strace opens `.snakemake/incomplete`.
- Generated per-rule unit tests (the checked-in 9.16.2 output) run with `--notemp`, `--allowed-rules`, and byte comparison via `cmp` or a compression-specific `*cmp`.
- `log_fmt_shell(stdout=, stderr=, append=)` is per stream. The no-append form truncates. The append form does not.

## 16. What changed across 7, 8, and 9

The changelog from `## [9.27.0]` through `## [3.4]` (all 5230 lines) is catalogued in `DOCS.md`. The 7–9 breaks a port must assume:

- 7.0.0: Python `>=3.7`.
- 7.8.0 (`#1663`): automatic rerun on params, code, input set, software stack.
- 7.20.0 (`#1861`, `#2154`): human-friendly resources; `hh:mm:ss` runtime no longer parses.
- 7.30.2 (`#2369`): Python 3.9, reverted in 7.31.1 (`#2372`).
- 8.0.0: removal of `dynamic`, `version`, `subworkflow`; remotes become storage plugins; executors become plugins; `--use-conda` / `--use-singularity` deprecated; versioned profiles; dataclass API. Default `mem` assumes at most 8 GB.
- 8.11.0 (`#2691`): JSONL benchmarks.
- 8.20.6 (`#3121`): mamba deprecated.
- 8.28.0: 1 MB checksum threshold (`#3267`); metadata older than the current format is not a rerun trigger (`#3259`); missing `SNAKEMAKE_OUTPUT_CACHE` warns (`#3270`).
- 9.0.0 (`#3107`): logger plugins. The only breaking heading in 9.0.0.
- 9.2.0 (`#3531`): `--cores` required again for local runs.
- 9.11.9 (`#3769`) / 9.13.5 (`#3810`): empty-file error introduced and reverted.
- 9.17.3 (`#4116`): accidental script type-checking break, documented after the fact.
- 9.19.0 (`#4087`): `profile.yaml`.
- 9.20.0 (`#4053`, `#4151`): runtime override is minutes; named multi-output cache.
- 9.22.0 (`#4108`): `temp` pathvar.

Deposited anneal_repro provenance was produced with Snakemake 9.22.0. This digest is 9.27.0. Pin the port to `>=9.20,<10` so the runtime-unit fix and the metadata format this text describes are both present. `snakemake-minimal >=8` admits profiles and resource behaviour this plan does not test.
