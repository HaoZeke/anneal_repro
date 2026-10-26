# Coverage manifest

This file is the completeness record for the knowledge base under `docs/snakemake-kb/`.
A section that says complete was read for the scope named in that section.
Wrappers and the catalog are complete at structure level. Expected-results fixtures were not part of the line-by-line ask.

## Checkouts

All clones are the default branch, depth 1, taken on 2026-10-26.

| Repository | Commit | Version in tree |
|---|---|---|
| `snakemake/snakemake` | `1c67a66cbe14bbb91fa54c960c4e26d8de2b171f` | 9.27.0 (`pyproject.toml`; changelog tag 9.27.0 is 2026-09-11, commit is later) |
| `snakemake/snakemake-interface-common` | `92e5024be3d2f1b322f425f8036dbb4876f1d624` | 1.24.0 |
| `snakemake/snakemake-interface-executor-plugins` | `05712ed6f1932522a616e16b504040a423404c0e` | 9.4.0 |
| `snakemake/snakemake-interface-storage-plugins` | `042c6accc0a1c7afe9d450994074248d1c306ee8` | 4.4.1 |
| `snakemake/snakemake-interface-report-plugins` | `12ce5cbbf0b5a5b6daad9a610191432e4e5fa5de` | 2.0.1 |
| `snakemake/snakemake-executor-plugin-slurm` | `8c2af56eb7dd1e0b78866691d6981f1d8327e0db` | 2.8.0 |
| `snakemake/snakemake-wrappers` | `8e1e0e48e42f9f8a57ee49929bfc37ce68a3071f` | release 9.19.3 |
| `snakemake/snakemake-workflow-catalog` | `a0b317d233e579d8da56f3c7757ea34d7905dcfb` | catalog data format 3 |
| `snakemake-workflows/snakemake-workflow-template` | `28ddb974333d1239038c9599c9a4ef8cfc27c704` | tag v1.3.0 |
| `snakemake-workflows/docs` | `aa23562353be8971cb5983cebbaf92ad54462867` | README only |

anneal_repro HEAD at the time of the audit: `89552d8dc4d4ff6fd4a01309c5491ff4dda69630`.

## Snakemake `src/`

Every file under `src/` was read to EOF. 174 files, 39039 lines.
137 of them are `.py` (36145 lines). The rest are templates, HTML, CSS, and shell fragments that live in `src/` and are listed below.
Each batch note names every path and the line count matches `wc -l` style batch totals below.

| Batch | Files | Lines |
|---|---:|---:|
| `src-00` | 11 | 2676 |
| `src-01` | 21 | 3965 |
| `src-02` | 4 | 4171 |
| `src-03` | 16 | 4745 |
| `src-04` | 20 | 4541 |
| `src-05` | 37 | 4781 |
| `src-06` | 35 | 3866 |
| `src-07` | 10 | 4625 |
| `src-08` | 18 | 3006 |
| `src-09` | 2 | 2663 |
| **total** | **174** | **39039** |

| Lines | Path |
|---:|---|
| 21 | `src/snakemake/__init__.py` |
| 4 | `src/snakemake/__main__.py` |
| 861 | `src/snakemake/api.py` |
| 577 | `src/snakemake/assets/__init__.py` |
| 530 | `src/snakemake/benchmark.py` |
| 87 | `src/snakemake/caching/__init__.py` |
| 153 | `src/snakemake/caching/hash.py` |
| 165 | `src/snakemake/caching/local.py` |
| 128 | `src/snakemake/caching/rule.py` |
| 66 | `src/snakemake/caching/storage.py` |
| 84 | `src/snakemake/checkpoints.py` |
| 2354 | `src/snakemake/cli.py` |
| 6 | `src/snakemake/common/__init__.py` |
| 103 | `src/snakemake/common/argparse.py` |
| 43 | `src/snakemake/common/configfile.py` |
| 33 | `src/snakemake/common/constants.py` |
| 85 | `src/snakemake/common/git.py` |
| 522 | `src/snakemake/common/misc.py` |
| 56 | `src/snakemake/common/prefix_lookup.py` |
| 17 | `src/snakemake/common/report.py` |
| 96 | `src/snakemake/common/tbdstring.py` |
| 242 | `src/snakemake/common/tests/__init__.py` |
| 0 | `src/snakemake/common/tests/testcases/__init__.py` |
| 38 | `src/snakemake/common/tests/testcases/groups/Snakefile` |
| 0 | `src/snakemake/common/tests/testcases/groups/__init__.py` |
| 1 | `src/snakemake/common/tests/testcases/groups/caption.rst` |
| 50 | `src/snakemake/common/tests/testcases/simple/Snakefile` |
| 0 | `src/snakemake/common/tests/testcases/simple/__init__.py` |
| 1 | `src/snakemake/common/tests/testcases/simple/caption.rst` |
| 4 | `src/snakemake/common/typing.py` |
| 24 | `src/snakemake/common/workdir_handler.py` |
| 290 | `src/snakemake/cwl.py` |
| 3460 | `src/snakemake/dag.py` |
| 16 | `src/snakemake/decorators.py` |
| 415 | `src/snakemake/deployment/__init__.py` |
| 280 | `src/snakemake/deployment/containerize.py` |
| 713 | `src/snakemake/exceptions.py` |
| 24 | `src/snakemake/executors/__init__.py` |
| 87 | `src/snakemake/executors/dryrun.py` |
| 113 | `src/snakemake/executors/google_lifesciences_helper.py` |
| 3 | `src/snakemake/executors/jobscript.sh` |
| 435 | `src/snakemake/executors/local.py` |
| 95 | `src/snakemake/executors/touch.py` |
| 385 | `src/snakemake/gui.html` |
| 178 | `src/snakemake/gui.py` |
| 1921 | `src/snakemake/io/__init__.py` |
| 55 | `src/snakemake/io/flags/__init__.py` |
| 21 | `src/snakemake/io/flags/access_patterns.py` |
| 53 | `src/snakemake/io/fmt.py` |
| 598 | `src/snakemake/iocontainers.py` |
| 27 | `src/snakemake/ioflags.py` |
| 37 | `src/snakemake/ioutils/__init__.py` |
| 68 | `src/snakemake/ioutils/as_py_module.py` |
| 69 | `src/snakemake/ioutils/branch.py` |
| 113 | `src/snakemake/ioutils/choose_f.py` |
| 5 | `src/snakemake/ioutils/collect.py` |
| 20 | `src/snakemake/ioutils/evaluate.py` |
| 29 | `src/snakemake/ioutils/exists.py` |
| 51 | `src/snakemake/ioutils/input.py` |
| 235 | `src/snakemake/ioutils/lookup.py` |
| 56 | `src/snakemake/ioutils/prepend_param.py` |
| 75 | `src/snakemake/ioutils/rule_items_proxy.py` |
| 78 | `src/snakemake/ioutils/subpath.py` |
| 1942 | `src/snakemake/jobs.py` |
| 86 | `src/snakemake/linting/__init__.py` |
| 16 | `src/snakemake/linting/links.py` |
| 136 | `src/snakemake/linting/rules.py` |
| 108 | `src/snakemake/linting/snakefiles.py` |
| 822 | `src/snakemake/logging.py` |
| 314 | `src/snakemake/modules.py` |
| 276 | `src/snakemake/notebook.py` |
| 42 | `src/snakemake/output_index.py` |
| 1381 | `src/snakemake/parser.py` |
| 154 | `src/snakemake/path_modifier.py` |
| 153 | `src/snakemake/pathvars.py` |
| 733 | `src/snakemake/persistence/__init__.py` |
| 348 | `src/snakemake/persistence/db.py` |
| 264 | `src/snakemake/persistence/file.py` |
| 90 | `src/snakemake/profiles.py` |
| 5 | `src/snakemake/remote/AzBlob.py` |
| 5 | `src/snakemake/remote/EGA.py` |
| 5 | `src/snakemake/remote/FTP.py` |
| 5 | `src/snakemake/remote/GS.py` |
| 5 | `src/snakemake/remote/HTTP.py` |
| 5 | `src/snakemake/remote/NCBI.py` |
| 5 | `src/snakemake/remote/S3.py` |
| 5 | `src/snakemake/remote/S3Mocked.py` |
| 5 | `src/snakemake/remote/SFTP.py` |
| 5 | `src/snakemake/remote/XRootD.py` |
| 11 | `src/snakemake/remote/__init__.py` |
| 5 | `src/snakemake/remote/dropbox.py` |
| 5 | `src/snakemake/remote/gfal.py` |
| 5 | `src/snakemake/remote/gridftp.py` |
| 5 | `src/snakemake/remote/iRODS.py` |
| 5 | `src/snakemake/remote/webdav.py` |
| 5 | `src/snakemake/remote/zenodo.py` |
| 801 | `src/snakemake/report/__init__.py` |
| 32 | `src/snakemake/report/common.py` |
| 192 | `src/snakemake/report/html_reporter/__init__.py` |
| 27 | `src/snakemake/report/html_reporter/common.py` |
| 8 | `src/snakemake/report/html_reporter/data/__init__.py` |
| 15 | `src/snakemake/report/html_reporter/data/categories.py` |
| 1 | `src/snakemake/report/html_reporter/data/common.py` |
| 45 | `src/snakemake/report/html_reporter/data/configfiles.py` |
| 11 | `src/snakemake/report/html_reporter/data/metadata.py` |
| 233 | `src/snakemake/report/html_reporter/data/packages.py` |
| 30 | `src/snakemake/report/html_reporter/data/results.py` |
| 128 | `src/snakemake/report/html_reporter/data/rulegraph.py` |
| 44 | `src/snakemake/report/html_reporter/data/rules.py` |
| 22 | `src/snakemake/report/html_reporter/data/runtimes.py` |
| 22 | `src/snakemake/report/html_reporter/data/timeline.py` |
| 0 | `src/snakemake/report/html_reporter/template/__init__.py` |
| 0 | `src/snakemake/report/html_reporter/template/components/__init__.py` |
| 23 | `src/snakemake/report/html_reporter/template/components/abstract_menu.js` |
| 346 | `src/snakemake/report/html_reporter/template/components/abstract_results.js` |
| 35 | `src/snakemake/report/html_reporter/template/components/abstract_view_manager.js` |
| 77 | `src/snakemake/report/html_reporter/template/components/app.js` |
| 111 | `src/snakemake/report/html_reporter/template/components/breadcrumbs.js` |
| 20 | `src/snakemake/report/html_reporter/template/components/button.js` |
| 25 | `src/snakemake/report/html_reporter/template/components/category.js` |
| 21 | `src/snakemake/report/html_reporter/template/components/common.js` |
| 96 | `src/snakemake/report/html_reporter/template/components/content.js` |
| 75 | `src/snakemake/report/html_reporter/template/components/icon.js` |
| 15 | `src/snakemake/report/html_reporter/template/components/list_heading.js` |
| 15 | `src/snakemake/report/html_reporter/template/components/list_item.js` |
| 64 | `src/snakemake/report/html_reporter/template/components/menu.js` |
| 62 | `src/snakemake/report/html_reporter/template/components/metadata.js` |
| 274 | `src/snakemake/report/html_reporter/template/components/navbar.js` |
| 23 | `src/snakemake/report/html_reporter/template/components/report_info.js` |
| 225 | `src/snakemake/report/html_reporter/template/components/result_info.js` |
| 87 | `src/snakemake/report/html_reporter/template/components/result_view_button.js` |
| 38 | `src/snakemake/report/html_reporter/template/components/rule_graph.js` |
| 102 | `src/snakemake/report/html_reporter/template/components/rule_info.js` |
| 47 | `src/snakemake/report/html_reporter/template/components/search_results.js` |
| 23 | `src/snakemake/report/html_reporter/template/components/stats.js` |
| 21 | `src/snakemake/report/html_reporter/template/components/subcategory.js` |
| 110 | `src/snakemake/report/html_reporter/template/components/toggle.js` |
| 112 | `src/snakemake/report/html_reporter/template/index.html.jinja2` |
| 7 | `src/snakemake/report/html_reporter/template/logo.svg` |
| 42 | `src/snakemake/report/html_reporter/template/style.css` |
| 64 | `src/snakemake/report/rulegraph_spec.py` |
| 162 | `src/snakemake/report.css` |
| 1387 | `src/snakemake/resources.py` |
| 113 | `src/snakemake/ruleinfo.py` |
| 1505 | `src/snakemake/rules.py` |
| 0 | `src/snakemake/scheduling/__init__.py` |
| 134 | `src/snakemake/scheduling/greedy.py` |
| 693 | `src/snakemake/scheduling/job_scheduler.py` |
| 261 | `src/snakemake/scheduling/milp.py` |
| 1092 | `src/snakemake/script/__init__.py` |
| 0 | `src/snakemake/settings/__init__.py` |
| 45 | `src/snakemake/settings/enums.py` |
| 482 | `src/snakemake/settings/types.py` |
| 413 | `src/snakemake/shell.py` |
| 907 | `src/snakemake/sourcecache.py` |
| 460 | `src/snakemake/spawn_jobs.py` |
| 235 | `src/snakemake/storage.py` |
| 23 | `src/snakemake/target_jobs.py` |
| 86 | `src/snakemake/template_rendering/__init__.py` |
| 15 | `src/snakemake/template_rendering/jinja2.py` |
| 16 | `src/snakemake/template_rendering/yte.py` |
| 135 | `src/snakemake/unit_tests/__init__.py` |
| 0 | `src/snakemake/unit_tests/templates/__init__.py` |
| 68 | `src/snakemake/unit_tests/templates/common.py.jinja2` |
| 18 | `src/snakemake/unit_tests/templates/conftest.py.jinja2` |
| 72 | `src/snakemake/unit_tests/templates/ruletest.py.jinja2` |
| 33 | `src/snakemake/utils/__init__.py` |
| 49 | `src/snakemake/utils/argvquote.py` |
| 159 | `src/snakemake/utils/format.py` |
| 283 | `src/snakemake/utils/misc.py` |
| 188 | `src/snakemake/utils/paramspace.py` |
| 259 | `src/snakemake/utils/validate.py` |
| 2514 | `src/snakemake/workflow.py` |
| 149 | `src/snakemake/wrapper.py` |

## Documentation pages

Complete. Every path in the docs batch was read to EOF. 54 files, 12346 lines.
The ten images under `docs/` are described in the section below and in `DOCS.md`.
`project_info/history.md` includes `CHANGELOG.md` by reference. The changelog was read as its own file.
Line counts are content lines through EOF. Nineteen files have no trailing newline, so `wc -l` is one smaller. The batch and the docs note agree on the splitlines counts.

| Lines | Path |
|---:|---|
| 177 | `docs/Makefile` |
| 46 | `docs/_static/custom.css` |
| 20 | `docs/_static/gurubase-widget.js` |
| 6 | `docs/_static/sphinx-argparse.css` |
| 5 | `docs/_templates/toc.html` |
| 327 | `docs/conf.py` |
| 58 | `docs/executing/caching.rst` |
| 564 | `docs/executing/cli.rst` |
| 34 | `docs/executing/executors.rst` |
| 47 | `docs/executing/grouping.rst` |
| 31 | `docs/executing/interoperability.rst` |
| 29 | `docs/executing/monitoring.rst` |
| 36 | `docs/executing/provenance.rst` |
| 197 | `docs/getting_started/installation.rst` |
| 587 | `docs/getting_started/migration.rst` |
| 208 | `docs/index.rst` |
| 62 | `docs/project_info/authors.rst` |
| 57 | `docs/project_info/citations.rst` |
| 161 | `docs/project_info/codebase.rst` |
| 337 | `docs/project_info/contributing.rst` |
| 787 | `docs/project_info/faq.rst` |
| 6 | `docs/project_info/history.md` |
| 10 | `docs/project_info/license.rst` |
| 40 | `docs/project_info/more_resources.rst` |
| 17 | `docs/requirements.txt` |
| 68 | `docs/snakefiles/best_practices.rst` |
| 229 | `docs/snakefiles/configuration.rst` |
| 171 | `docs/snakefiles/debugging_workflows.rst` |
| 902 | `docs/snakefiles/deployment.rst` |
| 35 | `docs/snakefiles/foreign_wms.rst` |
| 425 | `docs/snakefiles/modularization.rst` |
| 354 | `docs/snakefiles/reporting.rst` |
| 3692 | `docs/snakefiles/rules.rst` |
| 297 | `docs/snakefiles/storage.rst` |
| 59 | `docs/snakefiles/testing.rst` |
| 7 | `docs/snakefiles/utils.rst` |
| 71 | `docs/snakefiles/writing_snakefiles.rst` |
| 226 | `docs/tutorial/additional_features.rst` |
| 391 | `docs/tutorial/advanced.rst` |
| 553 | `docs/tutorial/basics.rst` |
| 460 | `docs/tutorial/interaction_visualization_reporting/tutorial.rst` |
| 72 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/Snakefile` |
| 9 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/download.yaml` |
| 13 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/pystats.yaml` |
| 10 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/envs/rstats.yaml` |
| 53 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/get_data.py.ipynb` |
| 73 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/plot_horsepower_vs_mpg.py.ipynb` |
| 80 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/notebooks/plot_horsepower_vs_mpg.r.ipynb` |
| 1 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/cars.rst` |
| 1 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/horsepower_vs_mpg.rst` |
| 1 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/report/workflow.rst` |
| 58 | `docs/tutorial/interaction_visualization_reporting/workdir/workflow/resources/datavzrd/cars.yaml` |
| 147 | `docs/tutorial/setup.rst` |
| 39 | `docs/tutorial/tutorial.rst` |

## Changelog

Complete. `CHANGELOG.md` is 5230 lines and was read to EOF.
The last line points at the Bitbucket news archive for changes older than 3.4 (2015-07-18). That archive is not in the file.

Catalogued span is line 3 `## [9.27.0]` (2026-09-11) through line 5212 `## [3.4]` (2015-07-18).
`DOCS.md` records the 7.x–9.x breaks and the older behaviour that is still present in 9.27.

## Tests

Complete for the requested scope: every `tests/**/*.py` file and every Snakefile.

Python: **86 / 86** files, 10214 content lines, read to EOF. Eleven of them are empty package markers (0 bytes). None of the 86 files mentions Pixi.
The harness modules are `tests.py` (3678), `common.py` (659), `conftest.py` (148), `test_api.py` (396), `test_schema.py` (360), `test_persistence.py` (435), `test_expand.py` (67), `test_internals.py` (133), `test_io.py` (235), `test_logging.py` (663), `test_linting.py` (55), `test_script.py` (544), `test_software_directive.py` (399), `test_sourcecache.py` (238), `tests_using_conda.py` (493), `test_benchmark_leak.py` (125), `test_benchmark_process_gone.py` (123), `test_benchmark_pss.py` (76), `test_args.py` (14), `test_executor_test_suite.py` (32).
The other 66 are scripts, fake `qsub` stand-ins, and unit tests that live beside Snakefiles. `CODE.md` records what they lock: remote temp cleanup, storage-copy sanitation, `OutputIndex` and `PrefixLookup`, the logger plugin, generated unit tests, `log_fmt_shell`, script injection and `__real_file__`, pathlib notebooks, params pickling, and string `gpu_model` resources.
`tests/README.md` (10 lines) was read with the harness.

Snakefiles: **500 / 500** read to EOF, 12132 lines.
The last path is `tests/test_yaml_config/Snakefile`.
`tests/test_cluster_cancelscript/Snakefile.nonstandard` (13 lines) is included. It is two rules that sleep and touch outputs.

The tests tree contains 2018 files. `expected-results` fixtures, conda env fragments, and other non-Python companions were not opened one by one. The line-by-line ask was the Python files and the Snakefiles.

## Plugin interfaces

Complete. Python, Markdown, and TOML sources of the four interface repositories were read to EOF, and so were the leftover license, packaging, CI, and template files.

| Tree | Source files | Source lines |
|---|---:|---:|
| `snakemake-interface-common` | 17 | 1758 |
| `snakemake-interface-executor-plugins` | 22 | 2062 |
| `snakemake-interface-storage-plugins` | 14 | 1780 |
| `snakemake-interface-report-plugins` | 11 | 497 |
| **total** | **64** | **6097** |

Source line counts are content lines (`splitlines()`).

Also read to EOF, in every interface clone that has them:

- `LICENSE` (21 lines, MIT, copyright 2023 Snakemake Community; the four files match).
- `setup.cfg` (6 lines, flake8). Common, storage, and report use `max-line-length = 88`. Executor uses 106. All ignore `E203`.
- `.gitattributes` (2 lines: `pixi.lock` is `merge=binary`). Absent from report-plugins.
- `.gitignore` (166 lines and byte-identical for common, executor, and storage; report is 161 and stops at `poetry.lock`).
- `.github/workflows/conventional-prs.yml` (16 lines, semantic PR titles) and `release-please.yml` (common 43, executor 45, storage 45, report 51).
- `test.yml`: common 59 (Pixi: ruff format, ruff lint, mypy, tests; Pixi v0.42.1), executor 58 (same, mypy commented out), storage 56 (same, mypy commented out, Pixi version unpinned), report 93 (Poetry on Python 3.11: black, flake8, pytest under coverage).
- Common `src/snakemake_interface_common/py.typed` is an empty PEP 561 marker. The other three clones have none.
- Storage `.github/dependabot.yml` (11 lines, weekly pip). The other three clones have no dependabot file.

`snakemake_interface_executor_plugins/executors/jobscript.sh` is 3 lines:

```
#!/bin/sh
# properties = {properties}
{exec_job}
```

`src/snakemake/executors/jobscript.sh` in the main checkout is the same three lines. A custom `--jobscript` has to keep the `properties` and `exec_job` placeholders. The file adds no Slurm directives.

## Slurm executor plugin

Complete. Every file in `snakemake-executor-plugin-slurm` at `8c2af56` outside `.git` was read or, for the logo, viewed.

Package version 2.8.0. Depends on executor-plugins `>=9.4,<10`, interface-common `>=1.23,<2`, and `snakemake-executor-plugin-slurm-jobstep>=0.6,<1`.
`submit_string.py` lines 115–116 and 130–133 were re-read to confirm the truthiness checks on `runtime` and `mem_mb`.
`apply_mem_fudge` and the `disable_memory_fudge` setting were read with the array-submit path.

The 25 package, test, and doc files (9003 lines) are the behaviour source. The rest of the clone:

| Lines | Path |
|---:|---|
| 862 | `CHANGELOG.md` (0.1.0 through 2.8.0) |
| 1762 | `pixi.lock` (linux-64 only; test env resolves `snakemake` 9.23.1, executor-plugins 9.4.0, interface-common 1.23.0, slurm-jobstep 0.6.1, Python 3.14.6) |
| 63 | `.github/workflows/ci.yml` (ruff format, ruff lint, pytest under coverage; `setup-slurm-action`; MySQL 8.0 on port 8888) |
| 23 | `.github/workflows/stale.yml` |
| 54 | `.github/workflows/announce-release.yml` |
| 43 | `.github/workflows/release-please.yml` |
| 16 | `.github/workflows/conventional-prs.yml` |
| 31 | `.github/ISSUE_TEMPLATE/bug_report.md` |
| 20 | `.github/ISSUE_TEMPLATE/feature_request.md` |
| 1 | `.github/ISSUE_TEMPLATE/config.yml` |
| 11 | `.github/dependabot.yml` |
| 15 | `.coderabbit.yaml` |
| 125 | `upgrade_dependencies.py` |
| 81 | `.gitpod.yml` |
| 21 | `LICENSE` (same MIT text as the interfaces) |
| 165 | `.gitignore` |

`pr_logo/logo_dark.png` is a wide black banner: a teal-green snake coiled into an S, the word snakemake, and a smaller line "A framework for reproducible data analysis". It carries no submission rules.

`CODE.md` records the changelog items that change submit behaviour (no-requeue in 2.8.0, the memory-array fudge switch in 2.8.0, job arrays in 2.6.0, integer `slurm_account` in 2.6.1). Nothing in the clone names terra or elja.

## Documentation images

Complete. Ten images under `docs/` carry a diagram, a UI, or a logo. Each was opened. Descriptions are in `DOCS.md`. `docs/logo-snake.svg` is the project mark and has no workflow content. The SVG's export header names a home directory; that path is not copied here.

## Wrappers, template, catalog

Complete at structure level, which is the requested scope. Not every wrapper and not every catalog entry.

- Wrappers: 79 files read in full (4770 lines) covering the contributing guide, `meta.yaml` conventions, environment pins, test harness, meta-wrapper layout, and CI. `test_wrappers.py` was not read in full (slices covering the header, the test-registration region, and a late assertion; the file is 5566 lines). The wrappers `CHANGELOG.md` was not read.
- Catalog `data.json`: 6565 repository records, not read entry by entry. One standardized record (the official template) was inspected, plus the generator schema and the inclusion docs.
- Template `v1.3.0`: layout, Snakefile, rules, schemas, catalog YAML, and profiles README were read. Template `CHANGELOG.md` was read only through line 40 of 114.
- `snakemake-workflows/docs`: the README (47 lines) was read. It points at the template and the catalog. It is not a second standard.

## Issues and pull requests

Repository: `snakemake/snakemake`. Pull date: 2026-10-26.

| Source | Issues | Pull requests | Total |
|---|---:|---:|---:|
| GitHub GraphQL connection totals | 2186 | 2170 | 4356 |
| REST `issues?state=all` paginated | 2185 | (included in the 4355) | 4355 |
| Search API | 2185 | 2170 | 4355 |
| Records stored and indexed | 2186 | 2170 | **4356** |

REST pagination omitted issue `#1661` (`Memory Profiling in Snakemake workflow`, open, label `enhancement`, 2022-05-17, author rschauner, empty body). A GraphQL walk of both connections found that single omission (`only-gql = [1661]`, `only-rest = []`). `#1661` was fetched by number and appended. Search agrees with the incomplete REST list, so search was not used as the completeness source.

Indexed states: issues open 997, issues closed 1189, pull requests open 136, merged 1779, closed-unmerged 255.

Issue numbers run from 1 to 4362. Gaps that are not records:

| Number | What the API returned |
|---:|---|
| 2945 | transferred to `snakemake/snakemake-plugin-catalog` issue 7 (closed), title `Snakemake Plugin Catalog only displays executor plugins` |
| 3666 | transferred to `snakemake/snakemake-executor-plugin-slurm` issue 331 (open), title `failed to open persistent connection to host:slurm:6819: Connection refused` |
| 4231, 4246, 4258, 4275 | HTTP 404 |

The index in `ISSUES-PRS.md` has one row per stored record (4356 rows): number, kind, state, labels, title, and the first non-empty body line truncated at 400 characters.
Rate limits did not stop the walk. The core REST quota was near 5900 remaining at the start and was not exhausted.

Complete. Full bodies, conversation comments, review comments, and nonempty review bodies were read. All sixteen files were read through the `BATCH COMPLETE` marker. The `===== #` line count (one body marker plus one end marker per record) was rechecked on `read-50` after a first pass said 1090. The file has 545, and its last line is the marker. `read-01` was counted the same way: 541 lines, 270 body markers, 271 end markers, last line `BATCH 01 COMPLETE`.

| File | `===== #` lines | Marker |
|---|---:|---|
| `read-00` | 541 | `BATCH 00 COMPLETE` |
| `read-01` | 541 | `BATCH 01 COMPLETE` |
| `read-10` | 544 | `BATCH 10 COMPLETE` |
| `read-11` | 544 | `BATCH 11 COMPLETE` |
| `read-20` | 543 | `BATCH 20 COMPLETE` |
| `read-21` | 543 | `BATCH 21 COMPLETE` |
| `read-30` | 546 | `BATCH 30 COMPLETE` |
| `read-31` | 546 | `BATCH 31 COMPLETE` |
| `read-40` | 545 | `BATCH 40 COMPLETE` |
| `read-41` | 545 | `BATCH 41 COMPLETE` |
| `read-50` | 545 | `BATCH 50 COMPLETE` |
| `read-51` | 545 | `BATCH 51 COMPLETE` |
| `read-60` | 546 | `BATCH 60 COMPLETE` |
| `read-61` | 546 | `BATCH 61 COMPLETE` |
| `read-70` | 546 | `BATCH 70 COMPLETE` |
| `read-71` | 546 | `BATCH 71 COMPLETE` |

Stored totals, already checked against the files, are 4356 bodies, 12564 conversation comments, 1599 nonempty review bodies, and 3199 review comments. The body markers across the sixteen files sum to 4356.

## This repository

Read to EOF for the audit:

- `README.org`
- `workflow/Snakefile`
- `workflow/jcc/campaign.smk`
- `workflow/jcc/occupancy.smk`
- `workflow/jcc/artifact_integrity.py`
- `workflow/scripts/write_provenance.py`
- `config/config.yaml`
- `config/smoke.yaml`
- `profiles/builder/config.yaml`
- `profiles/elja/config.yaml`
- `profiles/terra/config.yaml`
- `profiles/terra-local/config.yaml`
- `pixi.toml (through the task block that defines the environment and build-anneal)`
- `.github/workflows/verify.yml`
- `development/jcc/reference/README.org`
- `results_split/README.org (opening section that lists the deposited files)`
- `anneal/.gitrepo`
- `results_jcc/calibration/TERMINAL_OK (empty marker)`

Read for the constants and entry points the plan cites, not every function body:

- `workflow/jcc/analyze_hard_lj.py` (`REFERENCES`)
- `workflow/jcc/analyze_molslab.py` (`TARGETS`)
- `anneal/examples/cluster_bench.rs` (CLI spec and `reference()`)
- `anneal/examples/lj_cluster_search.rs` (opening, ledger, and CSA imports)
- `anneal/src/potentials.rs` (`PairKind`)
- `anneal/src/methods/mod.rs` (module list: `csa_cluster`, `parallel_tempering`)
- presence of `anneal/examples/molecular_cluster.rs`, `slab_adsorption.rs`, `minima_hopping.rs`, `wales_doye_bh.py`

Inventoried (line counts via `wc`, assertions via search) and not read as continuous prose:

- the remaining modules under `workflow/jcc/` and `workflow/scripts/` (`finalize_production.py`, `package_campaign.py`, `package_production.py`, `calibrate_census.py`, `validate_hard_lj_qualification.py`, `aiida_campaign.py`, and the smaller helpers)
- `workflow/tests/*.py`
- `development/jcc/reference/*.points`, `development/jcc/signatures/*.json`, `development/jcc/census_pairs/*.jsonl`
- `results_jcc/calibration/lj{75,98,102,104}.json` and `results_jcc/calibration/SHA256SUMS`
- `results_split/` generated tables, figures, `PROVENANCE.txt`, and `MANIFEST.txt` (the provenance file contains a node name and was not copied into this knowledge base)

Searches that came back empty, and are the basis for "not in the tree": `CREST`, `GOFEE`, `Sutton`, and named `GMIN` / `BCGA` binaries under `anneal/` and `workflow/`. `hw.json` and `zstd` do not appear in workflow sources.

## How the reads were checked

For each `src-*` batch and for `docs`, every batch path's basename appears in the corresponding note, and the note's coverage table lists the same line counts as the batch. `missing_name` was 0 for `src-00` through `src-09` and for `docs`.
Issue completeness was a GraphQL enumeration cross-checked against the REST jsonl, not a search-API total.
The changelog line count is `splitlines()` on the file (5230), which matches `wc -l` because the file ends in a newline.
The 86 test Python files were counted with `find` and their content lines sum to 10214.
Slurm clone completeness is `find -type f` excluding `.git`, matched against the table above plus the earlier 25-file source list.

