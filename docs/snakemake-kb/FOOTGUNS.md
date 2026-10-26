# Footguns

Each item is behaviour that will silently change a result, reject a job, or look fixed while staying wrong. Links are `snakemake/snakemake` issues and pull requests unless another repository is named. Code references are the checkout `1c67a66` and Slurm plugin `8c2af56` (package 2.8.0).

## Resources and Slurm

1. **`mem_mb: 0` and `runtime: 0` are omitted.** `snakemake_executor_plugin_slurm/submit_string.py` tests `job.resources.get("runtime")` and `job.resources.get("mem_mb")`. Integer 0 is false, so `sbatch` receives neither `-t` nor `--mem`. `occupancy.smk` sets `mem_mb: 0` on purpose so the 48-task elja allocation is not given an explicit memory flag. Replacing 0 with a positive default, or "fixing" the plugin to emit `--mem 0`, changes the submission.

2. **Human-friendly zero is not integer zero.** `runtime: "0s"` and `mem: "0 MB"` become 1. `runtime: 0` and `runtime: "0"` stay 0. Mixing them in a profile is a one-minute or one-megabyte job, or a missing flag, depending on the spelling.

3. **Runtime is integer minutes.** `"90"` is 90 minutes. `"6d"` is parsed by Snakemake into minutes before the plugin sees it, but a value that bypasses the parser is sent to `sbatch` unchanged and rejected. Before `#4053` (9.20.0) a CLI or profile override was interpreted as seconds. Profiles written against that bug request 60× too much walltime on 9.20+.

4. **`mem` plus `mem_mb` is `ResourceDuplicationError`.** The stored name is `mem_mb`. A rule that sets `mem_mb` and a profile that sets `mem` can collide after normalization.

5. **Decimal megabytes.** Non-decimal sizes divide by `1e6`, not `1024**2`. `5G` is 5000 `mem_mb`, not 5120. Tests lock the inferred mib/mb pairs (`5000MB` → mib 4769 and mb 5000).

6. **Profile `set-resources` overrides the rule.** A resource written in the Snakefile and again in the profile is the profile value. A resource written only in the Snakefile is kept. `campaign.smk` rule `ensemble` is not in the elja `set-resources` map, so its hardcoded partition, account, runtime, and memory win. `occupancy_ensemble` is in the map, so the profile wins even though the rule repeats the same numbers.

7. **`runtime` is excluded from generic resource scopes.** The Slurm plugin is what turns it into `-t`. An executor that does not know `runtime` will not see a walltime.

8. **Threads are `_cores`, not a Slurm flag by themselves.** `cpus_per_task` is a separate resource. Setting `threads: 4` does not set `--cpus-per-task`. The elja `sota_shard` override sets `cpus_per_task: 4`. A new rule that only sets `threads` will run with the default `cpus_per_task: 1` and four Snakemake threads inside one CPU. The other direction is the same trap: `shell.py` sets `OMP_NUM_THREADS` and the BLAS and MKL variables from `threads`, which defaults to 1. A rule that only raises `cpus_per_task` still runs OpenMP on one thread ([#521](https://github.com/snakemake/snakemake/issues/521)). Set `threads` and `cpus_per_task` to the same integer.

9. **QoS and constraint names.** The resource is `constraint`, not `slurm_constraint`. QoS may be the resource `qos` or the profile key `slurm-qos`. Both emit `--qos`.

10. **Account handling.** Only the first of a comma-separated account list is submitted. A numeric YAML account is stringified. Quote accounts that must keep leading zeros. `slurm-no-account` is declared by the plugin and never read.

11. **`slurm-no-requeue` and retries.** The plugin does not look at `job.attempt`. If a profile sets `restart-times: 1` and also lets Slurm requeue, a failed stochastic job can run twice under Slurm and again under Snakemake. Use `slurm-no-requeue` when a retry should be a new Snakemake attempt with a new seed or a larger `runtime`. Do not retry a sealed success.

12. **`slurm-keep-successful-logs: true` keeps logs and disables age cleanup.** Useful for provenance, unbounded on a long campaign. `slurm-init-seconds-before-status` defaults to 40. A value of 5 marks jobs visible sooner and increases `squeue` traffic. `max-jobs-per-second` is the other throttle.

13. **Array jobs copy the first job's resources, then the memory fudge may add `--mem`.** `apply_mem_fudge` increases `--mem` or `--mem-per-cpu` by enough to hold the base64 array payload (about three times the payload, at least 1 MB). If the command has neither flag, it appends `--mem`. `mem_mb: 0` is how `occupancy_ensemble` omits `--mem`. An array of those jobs would receive a small `--mem` and stop meaning "let the 48-task allocation size memory". `slurm-disable-memory-fudge: true` turns the addition off. Do not submit `occupancy_ensemble` as an array. The fudge does not run for a single `sbatch`. Do not put heterogeneous `runtime` or `mem_mb` in one Slurm array either.

14. **Group jobs are off on the local executor.** A profile that groups rules will group them on Slurm and run them separately on `profiles/builder`. A local dry-run still draws the groups ([#3435](https://github.com/snakemake/snakemake/issues/3435)). `#4362` (open) says `--notemp` is ignored for remote group jobs (regression reported in 9.11.4). A group-local `service()` or `pipe` whose consumers have wildcards fails on a remote executor ("marked as pipe or service but it has no consumer"), reported on 9.27.0 ([#4329](https://github.com/snakemake/snakemake/issues/4329), [#4333](https://github.com/snakemake/snakemake/issues/4333)). Do not group these benchmarks, and do not use pipes or service jobs.

15. **Non-interactive job shells.** `precommand` is where `module load` belongs. `.bashrc` is not read. The Slurm plugin's `docs/further.md` states this. terra and elja jobs that assume a login-shell module will fail looking for a binary the login node can see. Bash shell commands start with `set -euo pipefail` ([#138](https://github.com/snakemake/snakemake/issues/138)). `shell.prefix` replaces that string. A prefix that only sources a file turns pipefail off.

## Caching, benchmarks, metadata

16. **`benchmark:` plus between-workflow cache is a hard error** (`caching/rule.py`, `#2335`). A cache hit has nothing to write into the benchmark file.

17. **`cache: "hash-omit-software"` does not cache.** It sets only `omit_software`. `check()` no-ops. `cache: "omit-software"` sets output caching and omits software from the hash.

18. **`--cache rule_name` does nothing unless the rule already has a truthy `cache:`.** Missing `SNAKEMAKE_OUTPUT_CACHE` warns and disables the cache (`#3270`). It does not fail the run. A campaign can look cached and be recomputed.

19. **Local cache is world-writable** (`0o777` / `0o666`) and symlinks outputs back. Fine on a private scratch. Wrong on a shared directory with other users.

20. **`run:` bodies do not enter the cache code hash.** Script and notebook source do not enter it either. Those rerun through mtime. A cache key can stay stable across a script edit until the mtime check fires, and a `run:` edit can stay invisible to the cache.

21. **Metadata older than format 7 warns and is not a rerun trigger** (`#3259`). A job whose params changed under an old record can look up to date. Delete `.snakemake` metadata when moving a campaign onto 9.x rather than trusting the old db.

22. **`params_changed` is a set difference of serialized non-derived params, and only for record version `>= 6`.** A lambda in `params` that closes over a new config value may not show up as a param change. Write the value into `params` as a concrete object. The unused `vendor_pin` on `sota_shard` is this mechanism on purpose (`workflow/tests/test_shard_vendor_pin.py`). Deleting it as dead code stops `.gitrepo` commits from invalidating shards.

23. **Script and notebook mtime rerun even with no metadata.** Copying the repo with `cp -a` versus `git checkout` changes whether those rules rerun.

24. **Checksums cover inputs up to 1 MB** (`#3267`). Larger inputs rerun on mtime/size. A raw trace that is an input and is larger than 1 MB will not be content-hashed by Snakemake. The closed-world `SHA256SUMS` is the content hash. Keep it.

25. **`info_header` mints a new workflow id on every access.** Do not put that id in `hw.json` and expect two log lines from the same process to match.

26. **JSONL versus TSV is the file extension only.** `write_benchmark_records` checks `path.endswith(".jsonl")`. `benchmarks/job.jsonl.tmp` is TSV.

## DAG and language

27. **Checkpoint target is `output[0]`.** Extra checkpoint outputs are not what `IncompleteCheckpointException` waits for. `checkpoints.get()` expands wildcard lists as a Cartesian product ([#3562](https://github.com/snakemake/snakemake/issues/3562)). From 9.21.1 a missing checkpoint leaves a downstream file that already exists ([#4124](https://github.com/snakemake/snakemake/issues/4124)). 9.20.0, which the pin includes, is before that change.

28. **`immediate_submit` plus checkpoints is `WorkflowError`.** `until` / `omit-from` are recomputed after a checkpoint (`#3773`). `--allowed-rules` does not drop checkpoint rules from the DAG.

29. **Temp deletion waits while checkpoints are open.** A disk-full failure mode on a checkpoint workflow is often a temp file that is still live.

30. **Empty file paths.** 9.11.9 (`#3769`) rejected them. 9.13.5 (`#3810`) allows empty unused inputs again. Do not write a guard that assumes the 9.11.9 error.

31. **`include` restores the previous default target** unless `overwrite_default_target` is set. An included `rule all` does not become the default. The main Snakefile's first rule does. `campaign.smk` and `occupancy.smk` are separate snakefiles (`-s`), so each has its own default. Included into `workflow/Snakefile`, their `rule probe_all` / `rule occupancy` would not replace `rule all` unless they are the first rule or are named on the CLI.

32. **`localrules` does not apply module prefixes.** A module rule listed by its short name is not made local.

33. **First rule is the default.** A helper rule pasted above `rule all` becomes the thing `snakemake` builds.

34. **Lambdas in rule bodies are legal and discouraged.** They close over parse-time globals (`COMMIT`, `HOME`, `BUDGET`). Each job does not re-read the config. That is what you want for a frozen campaign and what you do not want if a profile overlay was supposed to change the shell.

35. **Config integer lists via `--config` become strings** (`#2099`, open). Schema validation then fails, or an ad hoc `int()` hides the coercion. Quote nothing and use a config file for integer lists.

36. **Digit-only profile values stay strings** (`#4119`). `slurm_account: 00123` is not the string `00123` in YAML. Quote it.

37. **`--cores` is required for local execution** (`#3531`). `#308` (open) is the older complaint. `profiles/builder` sets `cores: 32`, so it is fine. A bare `snakemake -s workflow/Snakefile` without a profile fails on 9.2+.

38. **`--jobs all` is rejected since 7.20.0** (`#2096`, open). Spell a number.

39. **`--reason` help text is self-contradictory** (`#1902`, open): deprecated, always true, default false. `reason: True` in a profile became `--reason=True` and broke on v8 (`#2552`, open). Do not put `reason:` in these profiles.

40. **`hh:mm:ss` runtime does not parse** (`#2154`, closed). Use `"90m"` or integer minutes.

41. **Python script type checking.** `#4116` documents an accidental break in what a `script:` may contain. A script that started failing after a patch-level bump is this, not a logic change. The changelog does not name the release that introduced the check.

42. **Dynamic resources.** `#3970` (closed, unlabeled resolution in the title) reports a break in 9.16.3. Prefer concrete `params` and profile `set-resources` over a resource callable that returns a structure the scheduler hashes differently across versions.

43. **Pulp API.** `#3289` (open) reports workflows broken by a pulp API change. The MILP scheduler is optional. These benchmarks should use the greedy scheduler unless there is a measured reason not to. `greediness` outside `[0, 1]` raises.

## Scientific-workflow footguns specific to this port

44. **A shell that exits 0 without creating `{output}` fails the job** with a missing-output error after the work ran. `campaign.smk` rule `ensemble` tests `TERMINAL_OK` and never creates the `.sealed` file. `occupancy.smk` does `touch {output}`. The ensemble rule will run the campaign and then be marked failed.

45. **Shared `SOURCE_COMMIT` is a race.** Both JCC snakefiles `printf` the commit into one file in the shared source tree. Parallel jobs with different commits, or a job that reads the file while another writes it, record the wrong commit. Write the commit into the job's own output directory.

46. **Pre-created output directories.** Snakemake creates parent directories of outputs. The ensemble runner refuses to start in a directory that already exists. The seal path is outside the ensemble tree for that reason. `rmdir` of the ensemble directory is best-effort. A non-empty directory is not removed, and the runner then refuses to start.

47. **`restart-times: 1` on a stochastic search.** A retry repeats the search. If the first attempt wrote partial traces and the second appends, the seal mixes two attempts. Delete the output directory at the start of the shell, or refuse to start when it exists (occupancy already exits 2 when `state/` is non-empty). The seal file must be the last write.

48. **Absolute `$HOME` defaults.** `campaign.smk` and `occupancy.smk` default the source tree, the output root, and a qualifier Python to paths under `$HOME`. The workflow is then unreproducible on any other account, and Snakemake does not hash those directories because they are not declared outputs.

49. **`manifest` hashes whatever is under `results/`.** `find . -type f` includes stray logs, caches, and partial files. It is not the closed-world check `artifact_integrity.py` implements. A deposit manifest built this way can bless a file that no rule declared.

50. **`platform.platform()` includes the node name.** `write_provenance.py` writes that string into `PROVENANCE.txt`. A committed provenance file then names the build host. Hardware belongs in `hw.json` (CPU model, partition, memory), not in a hostname.

51. **Outer Pixi is not a `pixi:` directive.** `#3915` is open. Per-rule `conda:` will create a second environment and surprise anyone who expects the Pixi lock. Pick one: the locked Pixi env for the whole campaign, recorded by hashing `pixi.lock`, which is what `write_provenance.py` already does. Do not add a no-op `conda:` that points at a different solver.

52. **`snakemake-minimal >=8`.** 8.x and 9.x disagree on profile filenames, the logger API, the runtime override unit, and metadata format 7. Pin `>=9.20,<10` before trusting this digest.

53. **Network filesystem metadata.** 9.21.0 (`#4152`) detects a network FS and changes sqlite pragmas. A `.snakemake` directory on NFS that was copied from a local disk can still be wrong. One metadata directory per campaign, on the filesystem the jobs share.

54. **`contracts` is not a local rule.** On the elja and terra profiles it is submitted to Slurm. `cargo test` then depends on the compute-node toolchain. `proofs` and `repro_tests` are local. The asymmetry is easy to miss.

55. **Builder `keep-going: false` versus cluster `keep-going: true`.** A failed shard stops the workstation and does not stop the cluster. Paper tables can be built from a partial cluster run if a downstream rule does not check the matrix. `sota_combine` rejects incomplete matrices. New paper rules must do the same.

56. **Greedy temp priority.** The scheduler prefers jobs that free temp inputs. A rule that marks a large raw trace `temp()` will be scheduled for deletion as soon as its consumer finishes. Do not mark the only copy of a raw trace `temp` unless a zstd archive rule has already declared it as an input and the archive is the surviving output. A `temp()` file that is an input of a target rule with no outputs is kept ([#3537](https://github.com/snakemake/snakemake/issues/3537)). On a remote executor the cleanup is stricter in the other direction: an empty `unneeded_temp_files` set means the remote job must not delete temp files, and `subprocess_exec` never does (`test_remote_temp_cleanup.py`). `#4362` says `--notemp` is ignored for remote group jobs.

57. **Existing outputs and logs are deleted when the job starts.** `Job.remove_existing_output` removes every output that is not flagged `update`, and every log. A non-empty directory that is not `directory()` is left (`remove_non_empty_dir=False`). A `.sealed` file that already exists is deleted and must be created again as the last step. Raw data that is not a declared output is not deleted. This has been the behaviour since 3.8.0 and is still the function in 9.27. A directory output that is not marked `directory()` has been wrong since the 5.2.0 break.

58. **Storage `exists()` returns the first object.** Irrelevant while these campaigns stay on a shared POSIX filesystem. If raw archives move to an S3-compatible store, do not use a single `exists` as a per-file seal. Keep `SHA256SUMS`. Local copies of storage outputs are deleted for unfinished jobs this run will redo, and kept when the job or its group is already running (`test_dag_storage_sanitize.py`, 9.26.0). A different running group does not protect the file.

59. **A failed job deletes its outputs.** `--keep-incomplete` keeps them and still marks the job incomplete ([#164](https://github.com/snakemake/snakemake/issues/164)). Ctrl-C does the same ([#1871](https://github.com/snakemake/snakemake/issues/1871)). Removing `.snakemake` afterwards makes a partial trace look finished. Do not clear `.snakemake` to "unstick" a cell.

60. **Clock skew is a hard error after the job.** `dag.py` touches existing outputs, then raises `WorkflowError` if an output is still older than the newest input ([#3261](https://github.com/snakemake/snakemake/issues/3261)). A future-dated input is not fixed by that touch. The failure then takes the output with it (item 59). Do not copy inputs onto outputs with `cp -p` and expect the preserved mtime to win. The post-job touch is what makes a normal run safe.

61. **`profiles/default` is loaded automatically.** A `workflow/Snakefile` run looks for `profiles/default` and `workflow/profiles/default` unless `--workflow-profile none` ([#2310](https://github.com/snakemake/snakemake/issues/2310)). The named profiles in this repo are not on that path. Do not add `profiles/default` as a convenience copy of elja.

62. **One failed `sbatch` may stop the run even with `keep-going`.** That is the report in [#2536](https://github.com/snakemake/snakemake/issues/2536). The 9.27 scheduler stores `keep_going`. This note did not re-trace the submit-failure branch. Treat a submission error as fatal until a run shows otherwise, and do not rely on `keep-going` to skip a rejected occupancy job.

63. **`slurm_extra` may not repeat a flag the plugin already sets.** Plugin 2.8.0 raises `WorkflowError` for `--job-name`, `--mem`, `--time`, `--account`, `--partition`, `--cpus-per-task`, `--gres`, and the other flags in `validation.py`. Status queries use the run UUID as the job name. `--hint=nomultithread` is allowed. Do not smuggle `--mem` in through `slurm_extra`. That would undo `mem_mb: 0`.

64. **`--cores` caps `threads` on Slurm jobs.** `rules.py` applies that cap even when the executor is remote. `cores: all` is the login node's CPU count, so a 48-thread occupancy rule submitted from a smaller login node is silently reduced, and OpenMP follows. Leave `cores` unset on the Slurm profiles. [#3092](https://github.com/snakemake/snakemake/issues/3092).

65. **An old `.snakemake/metadata.db` does not gain the `software` column.** `create_all()` does not migrate. The error is `no such column: snakemake_metadata.software` ([#4359](https://github.com/snakemake/snakemake/issues/4359), [#4355](https://github.com/snakemake/snakemake/issues/4355)). Delete `.snakemake` when the campaign moves onto this 9.27 tree. Do not hand-edit the sqlite file, and do not delete `.snakemake` to hide a partial run (item 59).

66. **A CLI `--default-resources` key replaces the whole profile map.** [#3429](https://github.com/snakemake/snakemake/issues/3429). Pass the full map, or edit the profile. A one-key override drops `slurm_partition` and `slurm_account`.

67. **A comma in a wildcard is split on the cluster path.** Seeds, methods, and system names stay free of commas. [#2659](https://github.com/snakemake/snakemake/issues/2659).

68. **The vendor pin has to be a plain string in `params`, and it has to be the value itself.** `workflow.source_path()` changes every run ([#1805](https://github.com/snakemake/snakemake/issues/1805)). A config string that contains braces is parsed as wildcards unless a lambda returns it ([#2166](https://github.com/snakemake/snakemake/issues/2166)). Params that follow the first function have been omitted from the rerun record ([#3895](https://github.com/snakemake/snakemake/issues/3895)). `--benchmark-extended` cannot encode a `Path` or a numpy scalar ([#3916](https://github.com/snakemake/snakemake/issues/3916)).

69. **`--stats` is not a flag on 9.27.** `cli.py` in this checkout has no `--stats` argument. Snakemake 9 removed it. The thread names `--report` as the replacement ([#3523](https://github.com/snakemake/snakemake/issues/3523)). Paper tables come from rule outputs, not from that flag.

70. **A Snakefile that ends on an f-string needs a final newline.** Until 9.25.1 that file raises `SyntaxError` ([#3918](https://github.com/snakemake/snakemake/issues/3918), [#4269](https://github.com/snakemake/snakemake/pull/4269)). The pin includes that range. End every Snakefile with a newline.

71. **Overriding one imported rule can substitute the module's last rule.** Reported on 9.23.1 ([#4238](https://github.com/snakemake/snakemake/issues/4238), [#4147](https://github.com/snakemake/snakemake/issues/4147)). Keep each benchmark rule in the workflow that runs it.

72. **`ancient()` can hide a job whose own output is missing.** Reported when the only link from a rerun is an ancient input ([#4166](https://github.com/snakemake/snakemake/issues/4166)). [#4338](https://github.com/snakemake/snakemake/pull/4338) is the reported recheck and was not confirmed in checkout `1c67a66`. A missing seal behind an ancient calibration file may need a second invocation.
