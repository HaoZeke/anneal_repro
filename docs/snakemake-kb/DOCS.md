# Snakemake documentation digest

Source: `docs/` in `snakemake/snakemake` at `1c67a66cbe14bbb91fa54c960c4e26d8de2b171f`, which is what Read the Docs builds for snakemake.readthedocs.io. Every text path in the docs batch was read to EOF: **54 files, 12346 lines**. The ten images under `docs/` were opened and are described below. `project_info/history.md` only includes `../../CHANGELOG.md`. The changelog was read to EOF (5230 lines).

`executing/cli.rst` ends with an argparse directive. The rendered `--help` text is not in the source. Flag defaults below are only those written out in the narrative, the migration table, or the FAQ.

Nineteen files have no trailing newline. Line counts below are content lines through EOF (`splitlines()`), which matches the batch.

## Pages

| # | Path | Lines |
|---:|---|---:|
| 1 | `docs/Makefile` | 177 |
| 2 | `docs/_static/custom.css` | 46 |
| 3 | `docs/_static/gurubase-widget.js` | 20 |
| 4 | `docs/_static/sphinx-argparse.css` | 6 |
| 5 | `docs/_templates/toc.html` | 5 |
| 6 | `docs/conf.py` | 327 |
| 7 | `docs/executing/caching.rst` | 58 |
| 8 | `docs/executing/cli.rst` | 564 |
| 9 | `docs/executing/executors.rst` | 34 |
| 10 | `docs/executing/grouping.rst` | 47 |
| 11 | `docs/executing/interoperability.rst` | 31 |
| 12 | `docs/executing/monitoring.rst` | 29 |
| 13 | `docs/executing/provenance.rst` | 36 |
| 14 | `docs/getting_started/installation.rst` | 197 |
| 15 | `docs/getting_started/migration.rst` | 587 |
| 16 | `docs/index.rst` | 208 |
| 17 | `docs/project_info/authors.rst` | 62 |
| 18 | `docs/project_info/citations.rst` | 57 |
| 19 | `docs/project_info/codebase.rst` | 161 |
| 20 | `docs/project_info/contributing.rst` | 337 |
| 21 | `docs/project_info/faq.rst` | 787 |
| 22 | `docs/project_info/history.md` | 6 |
| 23 | `docs/project_info/license.rst` | 10 |
| 24 | `docs/project_info/more_resources.rst` | 40 |
| 25 | `docs/requirements.txt` | 17 |
| 26 | `docs/snakefiles/best_practices.rst` | 68 |
| 27 | `docs/snakefiles/configuration.rst` | 229 |
| 28 | `docs/snakefiles/debugging_workflows.rst` | 171 |
| 29 | `docs/snakefiles/deployment.rst` | 902 |
| 30 | `docs/snakefiles/foreign_wms.rst` | 35 |
| 31 | `docs/snakefiles/modularization.rst` | 425 |
| 32 | `docs/snakefiles/reporting.rst` | 354 |
| 33 | `docs/snakefiles/rules.rst` | 3692 |
| 34 | `docs/snakefiles/storage.rst` | 297 |
| 35 | `docs/snakefiles/testing.rst` | 59 |
| 36 | `docs/snakefiles/utils.rst` | 7 |
| 37 | `docs/snakefiles/writing_snakefiles.rst` | 71 |
| 38 | `docs/tutorial/additional_features.rst` | 226 |
| 39 | `docs/tutorial/advanced.rst` | 391 |
| 40 | `docs/tutorial/basics.rst` | 553 |
| 41 | `docs/tutorial/interaction_visualization_reporting/tutorial.rst` | 460 |
| 42 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/Snakefile` | 72 |
| 43 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/download.yaml` | 9 |
| 44 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/pystats.yaml` | 13 |
| 45 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/rstats.yaml` | 10 |
| 46 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/get_data.py.ipynb` | 53 |
| 47 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/plot_horsepower_vs_mpg.py.ipynb` | 73 |
| 48 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/plot_horsepower_vs_mpg.r.ipynb` | 80 |
| 49 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/cars.rst` | 1 |
| 50 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/horsepower_vs_mpg.rst` | 1 |
| 51 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/workflow.rst` | 1 |
| 52 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/resources/datavzrd/cars.yaml` | 58 |
| 53 | `docs/tutorial/setup.rst` | 147 |
| 54 | `docs/tutorial/tutorial.rst` | 39 |

The three one-line report captions are excluded from the Sphinx build via `exclude_patterns`. They are tutorial inputs, not documentation pages.

## What the docs say the project is

Snakemake is a workflow language on top of Python. A workflow is a set of rules. The DAG is inferred from inputs and outputs. The first rule is the default target. Rules may carry threads, resources, conda or container environments, scripts, wrappers, logs, benchmarks, and report captions.

The supported installation paths are Conda/Mamba, Pixi (for Snakemake itself and for development), and pip. Pixi is documented as a way to install and develop Snakemake, not as a per-rule environment directive.

## Best practices (`snakefiles/best_practices.rst`)

The page is short and points at the rest of the manual. It says:

- Run `snakemake --lint` before publishing. The linter has existed since 5.11. A `Snakefile` or `workflow/Snakefile` is discovered automatically.
- Format with Snakefmt. Python with Black.
- Use the GitHub actions `snakemake/snakemake-github-action` (tests and lint) and the Snakefmt action.
- Keep helper functions out of rules, for example in `workflow/rules/common.smk`. Avoid lambdas inside rules.
- Use the semantic helpers (`expand`, `multiext`, `lookup`, `branch`, `collect`, `ancient`, `temp`, `protected`) instead of reimplementing them.
- Annotate every rule with a versioned Conda or container environment.
- Annotate final results for the interactive report, including categories and labels.
- Config files and sample sheets are for experiment metadata. Threads, resources, and output folders are runtime configuration and belong in `--set-threads`, `--set-resources`, `--set-default-resources`, and `--directory`, or in a profile.
- Use wrappers. Contribute one when a rule appears in two workflows.
- Ship a minimal test dataset and run it on every commit.
- Publish with the standard directory layout and the workflow-catalog rules so usage docs are generated.
- Use Snakedeploy to deploy a public workflow onto local data.

Tutorial pages add:

- A rule `all` at the top. Further target rules may sit beside it and are selected by name when they have no wildcards.
- Logs under `logs/`, with the same wildcards as the outputs.
- Conda pins of at least major and minor version.
- Resolve ambiguous wildcards with directories before `ruleorder`.
- `shell.prefix` and `shell.executable` are for debugging, not for a released workflow.
- Do not build output paths by concatenating a central `outdir` variable.
- A named Conda env that already exists on the machine hampers reproducibility. Commit the env file.
- Pathvars in the config are discouraged.
- `run:` blocks of more than a few lines should be `script:` directives.
- Many small notebooks rather than one large one. A notebook rule needs a conda env with jupyter and the kernel.

## Directory layout (`snakefiles/deployment.rst`)

The recommended tree is:

```
workflow/Snakefile
workflow/rules/*.smk
workflow/envs/*.yaml
workflow/scripts/
workflow/notebooks/
workflow/profiles/default/profile.yaml
workflow/report/*.rst
config/config.yaml
results/
resources/
```

`workflow/Snakefile` is the auto-discovered entry. `.smk` is the extension for included snakefiles. Generated files go in `results/`. Small shipped inputs go in `resources/`.

A workflow-local profile for cluster `xyz` may live at `workflow/profiles/xyz_cluster/profile.yaml` and is selected with `--workflow-profile xyz_cluster`. `workflow/profiles/default/profile.yaml` is loaded when the user does not pass a profile.

The WorkflowHub extension adds `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `images/rulegraph.svg`, `workflow/documentation.md`, and `.tests/integration` plus `.tests/unit`. Unit tests can be generated with `snakemake --generate-unit-tests`.

`snakemake --archive` (since 3.10.0) packs git-tracked code, config, inputs, and conda packages. The archive is platform-specific. The documented publication path is GitHub plus the catalog, plus WorkflowHub, plus Zenodo for the archive.

The template at `v1.3.0` matches this shape and adds `workflow/schemas/*.schema.yaml` and `.snakemake-workflow-catalog.yml`. The catalog's own copy of the tree still says the template has no Snakefile. That sentence is stale relative to tag `v1.3.0`, which has a Snakefile, rules, envs, a script, schemas, and `.test/`.

## Config and schema validation (`snakefiles/configuration.rst`)

Three layers:

- `configfile:` loads YAML or JSON into the global `config`.
- `--config` and `--configfile` overwrite keys. Later files win. CLI `--config` overwrites files.
- `schema:` on a rule, or `snakemake.utils.validate(config, schema="...")`, checks JSON Schema. The template uses `validate` on both the config and the sample sheet.

PEPs are the documented way to carry a sample table with a schema. A plain CSV plus `validate` is what the template actually does.

Config is parsed as YAML. Digit-only scalars become ints unless quoted. Lists passed through `--config` have a long-open bug (`#2099`) where integer arrays become strings. A schema that says `type: integer` will then fail, which is the right failure. Do not coerce them back in an ad hoc parser and skip the schema.

`schema_version` inside a project YAML file is not Snakemake's schema directive. Snakemake will not enforce it.

## Wildcards, checkpoints, resources, benchmark

`rules.rst` is the language reference (3692 lines).

Wildcards are `{name}` or `{name,constraint}`. Constraints are regular expressions. Workflow-level `wildcard_constraints` and per-rule constraints both exist. Module constraints apply to the module's rules (7.25.1, `#2235`). Ambiguous rules are an error unless `ruleorder` or a more specific output decides.

Input functions see `wildcards` and must not assume output files of the same job exist yet. `expand` is a Python function, evaluated when the rule is defined unless it is deferred inside an input function or a checkpoint consumer.

Checkpoints: a consumer calls `checkpoints.rulename.get(**wildcards).output` and raises `IncompleteCheckpointException` until the checkpoint has run. The DAG is rebuilt. See `CODE.md` for the `output[0]` limit.

Resources: `resources:` takes names Snakemake knows (`mem`, `disk`, `runtime`, `tmpdir`, `gpu`) and arbitrary names the executor may read. Human-friendly strings are documented (`mem="5GB"`, `runtime="1d"`) since 7.20.0. The docs' claim that runtime converts to hours disagrees with the code, which stores minutes. Use integer minutes in profiles so the unit is obvious. `threads` is separate from `resources`.

`benchmark:` stores one TSV row per run, or one JSON object per line when the path ends in `.jsonl`. Columns match `CODE.md` section 4. Extended columns require `--benchmark-extended`. The docs say benchmarking is reliable for subprocesses (`shell`, `script`, `wrapper`). `repeat()` appends rows.

The benchmark file may be an input of a later rule. It must use the same wildcards as the outputs.

## Caching (`executing/caching.rst`)

Between-workflow caching stores outputs under `$SNAKEMAKE_OUTPUT_CACHE`, addressed by a hash of code, params, inputs, and software. `cache: true` on a rule, plus the environment variable, enables it. Modes that omit the software env from the hash are documented. The page does not emphasize the hard error when `benchmark:` is combined with caching. The code raises. The changelog entry is 7.30.2 `#2335`.

Do not cache a stochastic optimizer. The hash does not include the wall-clock sample path unless that path is an input.

## Modules, includes, wrappers (`snakefiles/modularization.rst`)

`include: "rules/foo.smk"` pastes rules into the current workflow. The default target is restored after the include unless the included file sets a new default.

`module` imports another workflow (local path, GitHub, GitLab, or `gitfile`) with a prefix, a config substitution, and optional `replace_prefix`. `use rule` copies selected rules into the current namespace and may override directives. A `use rule` that only overrides `output` still inherits params.

Wrappers: `wrapper: "v1.2.3/bio/tool"` fetches `wrapper.py` from the wrappers repository at that ref. The prefix is overridable with `--wrapper-prefix`.

`subworkflow:` and `dynamic` were removed in 8.0.0. Do not reintroduce them.

## Reports (`snakefiles/reporting.rst`) and provenance (`executing/provenance.rst`)

`report:` on an output points at an rst caption and sets category and labels. `snakemake --report report.zip` builds a self-contained HTML report of those outputs, the rules that produced them, the software environments, and the input provenance Snakemake recorded.

That is workflow provenance (which rule, which env, which code hash). It is not a scientific seal. It does not know `TERMINAL_OK`, a closed `SHA256SUMS`, a Slurm job id, or a hardware description. The port should keep the scientific seal and may additionally annotate the paper tables with `report:` so `--report` can display them. The seal remains the record of truth.

## Conda, containers, envmodules (`snakefiles/deployment.rst`)

Per-rule `conda:` points at an environment YAML. `container:` or `singularity:` points at an image. Global `container:` is inherited unless a rule sets `container(None)`.

The current flag is `--software-deployment-method` (`conda`, `apptainer`, or both). `--use-conda` and `--use-singularity` still parse and are deprecated.

`envmodules:` loads site modules. A cluster job's shell is non-interactive. A module load that lives only in `.bashrc` will not run. Put it in the rule or in the profile `precommand`.

Containers and conda can be combined. The docs want each rule's environment committed. A single outer environment for a whole scientific stack is a reproducibility choice the docs allow only as a named env file, and they warn that a pre-existing path env is weaker. This repository's outer Pixi lockfile is a committed, hashed environment. That is closer to a pinned env file than to an ambient module. It is not the per-rule `conda:` annotation the best-practices page asks for. See `REPO-AUDIT.md`.

## Profiles

Documented in the CLI and deployment pages, and in the migration guide.

- A profile is a directory of YAML or a single YAML file.
- Default file names: `config.v8+.yaml`, then `config.yaml`. Since 9.19.0 the preferred name is `profile.yaml`.
- Keys match CLI options without the leading dashes (`cores`, `jobs`, `latency-wait`, `rerun-incomplete`, `set-resources`, `default-resources`).
- `set-resources` maps rule names to resource dicts and overrides the rule body.
- Site accounts, partitions, and mail addresses do not belong in a published Snakefile. Mail is a submit-time `--set-resources` overlay. The anneal_repro README already does this for elja.

## Executors

`executing/executors.rst` is short. Execution backends are plugins since 8.0.0. The local executor is built in. Slurm, Kubernetes, Google Life Sciences, and the rest are external packages. `executor: slurm` loads `snakemake-executor-plugin-slurm`.

Grouping (`executing/grouping.rst`) submits several jobs as one cluster allocation. Pipes and service jobs have extra rules. Group jobs do not run as groups on the local executor. A local dry-run can still draw them (`#3435`). A group-local pipe or service whose consumers have wildcards fails on a remote executor (`#4329`, `#4333`).

## Diagrams and images

Ten files. Descriptions are of what is drawn, not of a rendered Read the Docs page.

- `docs/getting_started/img/cufflinks-dag.png`. A DAG. Green dashed boxes are files (`samples/a.fastq`, `samples/b.fastq`, `mapped/a.bam`, `mapped/b.bam`, `cufflinks/a/transcripts.gtf`, `cufflinks/b/transcripts.gtf`, `cuffmerge/merged.gtf`, `cuffdiff/gene_exp.diff`). Grey solid boxes are rule names (`sort`, `cufflinks`, `cuffmerge`, `cuffdiff`). Arrows run file to rule and rule to file.
- `docs/getting_started/img/c-dag.png`. A C compilation DAG. Green dashed boxes: `foo.c`, `bar.c`, `baz.c`, `foo.o`, `bar.o`, `baz.o`, `myprog`. Grey solid boxes: the compile rule three times, then link.
- `docs/getting_started/img/latex-dag.png`. A LaTeX DAG. Green dashed boxes: `a.tex`, `b.tex`, `c.tex`, `a.bbl`, `b.bbl`, `c.bbl`, `a.pdf`, `b.pdf`, `c.pdf`, `main.tex`, `main.bbl`, `main.pdf`. Grey solid boxes: `pdflatex` four times and `bibtex` four times.
- `docs/tutorial/workflow/dag_call.png`. The tutorial DAG. Green dashed boxes: `data/genome.fa`, `data/samples/A.fastq`, `data/samples/B.fastq`, `mapped_reads/A.bam`, `mapped_reads/B.bam`, `sorted_reads/A.bam`, `sorted_reads/B.bam`, `sorted_reads/A.bam.bai`, `sorted_reads/B.bam.bai`, `calls/all.vcf`. Grey solid boxes: `bwa_map` twice, `samtools_sort` twice, `samtools_index` twice, `bcftools_call`.
- `docs/tutorial/workflow/dag_index.png`. The same DAG plus a grey solid rule `all` at the bottom that consumes `calls/all.vcf`.
- `docs/snakefiles/images/report-toggles.png`. A screenshot of the report UI. The sidebar is "Results" with Runtime, Raw data, Filter, Aggregate, and Statistics. The main area is the Raw data category and lists result-file links.
- `docs/project_info/img/idea.png`. Three columns: text-based rules, then Snakemake, then automatic scalable workflow execution (parallelization, job scheduling, error recovery).
- `docs/project_info/img/architecture.svg`. An architecture diagram. The file has no SVG text nodes. The inkscape labels are: core, executor interface, storage interface, report interface, deployment interface, scheduler interface, language, cli, api, main package, interface package, Legend, log interface, partitioning interface, and interface package (upcoming). Edge direction is not labeled in extractable text.
- `docs/snakefiles/images/snakemake-notebook-demo.gif`. A screen recording of `snakemake --edit-notebook` opening a Jupyter notebook for a rule, editing a cell, and running it again.
- `docs/logo-snake.svg`. The project logo, a snake mark. No workflow content.

## Changelog

`CHANGELOG.md` is 5230 lines and was read to EOF. First header: `## [9.27.0]` (2026-09-11), line 3. The git checkout is later than that tag (`1c67a66`, 2026-10-19) and still reports version 9.27.0. The file ends at 3.4 (2015-07-18) with a link to a Bitbucket news archive for older notes. That archive was not fetched.

### 7.x, 8.x, and 9.x

Breaking changes recorded in that span (11 items, reverts counted once):

1. 9.0.0 logging plugins `#3107`.
2. 8.0.0 removal of `dynamic`, `version`, `subworkflow`.
3. 8.0.0 remote providers moved to storage plugins.
4. 8.0.0 executors moved to plugins `#2305`.
5. 8.0.0 `--use-conda` / `--use-singularity` deprecated.
6. 8.0.0 versioned profiles `#2498`.
7. 8.0.0 dataclass API `#2403`.
8. 7.30.2 Python 3.9 `#2369`, reverted 7.31.1 `#2372`.
9. 7.0.0 Python `>=3.7`.
10. 9.11.9 empty-file `WorkflowError` `#3769`, reverted 9.13.5 `#3810`.
11. 9.17.3 docs of an accidental script type-checking break `#4116`.

Deprecations a porter will hit: mamba (`#3121`, 8.20.6); `runtime="hh:mm:ss"` (`#1861`, `#2154`, 7.20.0).

Defaults that changed and matter here:

- 8.0.0 default memory assumes at most 8 GB.
- 8.28.0 checksum comparison up to 1 MB (`#3267`).
- 9.2.0 `--cores` required again (`#3531`).
- 9.6.3 default resources retuned (`#3656`); the changelog does not list the new numbers. The code defaults are in `CODE.md`.
- 9.19.0 profile filename `profile.yaml` (`#4087`).
- 9.20.0 runtime override unit fix (`#4053`).
- 9.21.0 sqlite pragmas on network filesystems (`#4152`).
- 9.22.0 `temp` pathvar (`#4108`).

Pixi entries in this span are packaging and docs (`#3369`, `#4046`, `#3664`). There is no `pixi:` directive.

### 6.x down to 3.4, still visible in 9.27

These are the older entries that explain a default or a deletion a 9.27 rule still hits. Patch-level bugfixes in between are in the file and are not repeated here.

- 6.1.0 (2021-04-01). Mamba became the default conda frontend (`--conda-frontend` could select conda). 8.20.6 later deprecated mamba (`#3121`). A global container can be turned off per rule.
- 6.0.0 (2021-02-26). Modules and rule inheritance. `--containerize`. Long shell commands use temp files. A job-grouping non-determinism bug was fixed.
- 5.31.0. `Paramspace`. The `name:` directive. Conda blocks `R_LIBS`, `PYTHONPATH`, `PERL5LIB`, and `PERLLIB` unless `--conda-not-block-envvars`.
- 5.30.0. Benchmarks report CPU time.
- 5.28.0. `script`, `notebook`, `wrapper`, and `cwl` paths may use wildcards and params.
- 5.26.1. The coin ILP solver is the default; if coin is absent, the scheduler falls back to greedy. Open `#3289` is the later pulp-API break in that optional path.
- 5.26.0. `--max-inventory-time` and `--scheduler-ilp-solver`.
- 5.20.0. An input function may raise to choose another DAG path.
- 5.14.0. `--conda-cleanup-envs` and `--conda-cleanup-pkgs` replace `--cleanup-conda`. Pipe jobs are always scheduled.
- 5.12.0. `cache: true` marks a rule eligible for between-workflow caching.
- 5.11.0. `--cores` became mandatory. The `container:` directive deprecates `singularity:` (the old name stayed functional). `envvars` directive. `--lint`.
- 5.10.0. Jupyter notebooks. `--threads rulename=N`. `expand(..., allow_missing=...)`.
- 5.8.0. Between-workflow caching. The changelog calls it "blockchain based"; the implementation is the hash cache in `CODE.md`.
- 5.5.1. Snakefile discovery: `Snakefile`, `snakefile`, `workflow/Snakefile`, `workflow/snakefile`.
- 5.4.0. Checkpoints. The `dynamic` flag is deprecated here and removed in 8.0.0.
- 5.2.4. Breaking: a `script:` path is relative to the Snakefile, and the script itself sees files relative to the script directory. See the rules page.
- 5.2.0. Breaking: a directory output must be marked `directory()`.
- 5.0.0. Group jobs and pipe outputs. The scheduler no longer prefers jobs with many downstream jobs.
- 4.4.0. The default shell is bash on Linux and macOS, falling back to `sh`. It is not the user's login shell. `shell.executable()` can override it and should not be set in a released workflow.
- 4.1.0. Configuration profiles (`--profile`). Resource functions may take `attempt`. The scheduler drops the largest temp files first.
- 4.0.0. Breaking metadata: 4.x does not see 3.x metadata, and it does not overwrite the old files. Python `>=3.5` at that release.
- 3.8.0. Deletes output files before execution and touches them afterwards (NFS). `wildcard_constraints`. Resource functions may take `input`. Params functions may take `input` and `resources`. The deletion is still `Job.remove_existing_output` in 9.27 (`CODE.md`).
- 3.6.0. `onstart` does not run on a dry-run. `params` no longer joins a list with spaces. `--until` and `--omit-from` arrived in 3.5.5.
- 3.5.2. The `script:` directive, shadow rules, and remote files.
- 3.4.2. Benchmarks changed from JSON to TSV. JSONL came back as an option in 8.11.0 when the path ends in `.jsonl`. Cluster mode requires `-j`.
- 3.4.1. A named input or output with one file is not forced into a list.

## Doc/code discrepancies

- Runtime unit. Some docstrings and older help text talk about hours. `resources.py` stores minutes. `#4053` fixed the CLI/profile override to match minutes.
- `hash-omit-software` sets the omit flag and does not enable output caching. The phrase "cache mode" in docs and changelog is easy to read as "this rule is cached".
- Wrapper contributing text says `.pin.yaml`. The wrappers tree uses `.pin.txt`.
- Catalog docs say the template has no Snakefile. Tag `v1.3.0` has one.
- `slurm-no-account` is a documented-looking setting that the plugin declares and does not read.
- `#1902` (open): `--reason` help text says the option is deprecated and always true, and also shows `default: False`.
- The migration page says Snakemake 8 was the only removal. 9.11.9 introduced a break that 9.13.5 reverted, and 9.17.3 documents an accidental script-typing break. The page's "only once" sentence is the intent, not the patch history.
- `#3915` asks for Pixi environments as a deployment method. The docs do not provide that directive. An outer Pixi env is consistent with the docs as they stand.
