# Snakemake documentation digest

Source: `docs/` in `snakemake/snakemake` at `1c67a66cbe14bbb91fa54c960c4e26d8de2b171f`, which is what Read the Docs builds for snakemake.readthedocs.io. Every path in the docs batch was read to EOF: **54 files, 12346 lines**. Binary images under `docs/` were not in that batch and were not read. `project_info/history.md` only includes `../../CHANGELOG.md`. The changelog was read separately (see below).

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

Grouping (`executing/grouping.rst`) submits several jobs as one cluster allocation. Pipes and service jobs have extra rules. Group jobs do not run as groups on the local executor.

## Changelog 7.x, 8.x, 9.x

`CHANGELOG.md` is 5231 lines. Lines 1–3800 were read. The catalogue stops at `## [7.0.0]` (line 3328). The next header is `### [6.15.5]` at line 3355. Lines 3356–3800 are 6.x and were read but not catalogued. Lines 3801–5231 (older 6.x and below) were not read. The requested range is 7, 8, and 9, which is fully inside the catalogued span.

First header: `## [9.27.0]` (2026-09-11), line 3. The git checkout is later than that tag (`1c67a66`, 2026-10-19) and still reports version 9.27.0.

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

## Doc/code discrepancies

- Runtime unit. Some docstrings and older help text talk about hours. `resources.py` stores minutes. `#4053` fixed the CLI/profile override to match minutes.
- `hash-omit-software` sets the omit flag and does not enable output caching. The phrase "cache mode" in docs and changelog is easy to read as "this rule is cached".
- Wrapper contributing text says `.pin.yaml`. The wrappers tree uses `.pin.txt`.
- Catalog docs say the template has no Snakefile. Tag `v1.3.0` has one.
- `slurm-no-account` is a documented-looking setting that the plugin declares and does not read.
- `#1902` (open): `--reason` help text says the option is deprecated and always true, and also shows `default: False`.
- The migration page says Snakemake 8 was the only removal. 9.11.9 introduced a break that 9.13.5 reverted, and 9.17.3 documents an accidental script-typing break. The page's "only once" sentence is the intent, not the patch history.
- `#3915` asks for Pixi environments as a deployment method. The docs do not provide that directive. An outer Pixi env is consistent with the docs as they stand.
