# Profiles

`builder` and `terra-local` are local executors. They set `cores`. `terra` and
`elja` are Slurm executors. They set `jobs` and do not set `cores`.

`keep-going` stays false on `builder` and true on the cluster profiles. A
multi-day matrix should not abort on the first bad cell. Paper combiners still
fail when a declared input is missing, because each combiner lists its inputs.

Search rules use `restart-times: 0`. Incomplete jobs are rerun because
`rerun-incomplete` is true and the seal is absent. The Slurm profiles set
`slurm-no-requeue` so a retry cannot land on a requeued allocation.

`mem_mb: 0` on `occupancy_ensemble` is intentional. The Slurm plugin omits
`--mem` when the value is false. Do not replace it with a positive default.
The elja profile sets that rule's runtime to 5760 minutes. The rule does not
repeat a shorter runtime. terra has 32 cores, so it has no
`occupancy_ensemble` resources. Leave `occupancy_allowed` false unless the
submission is the 48-core allocation.

The elja account stays in `default-resources`. terra has no account. Do not
add one.

Submit cluster jobs from the `cluster` Pixi environment, which carries the
Slurm plugin. The default environment registers the name and then refuses
the job, with a message that points at `pixi run -e cluster`.

Profiles do not group rules and do not request a stats file. Resources use
`mem_mb` and do not also set `mem`. A local run and a cluster run both
execute each rule on its own. There is no pipe or service job.
