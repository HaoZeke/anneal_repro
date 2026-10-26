# Running the reproduction

The default environment is Snakemake 9.22.0. The cluster environment is
Snakemake 9.27.1. Those are the versions `pixi.lock` resolves. Install them
with Pixi. The default environment lints and runs local jobs. Cluster
submission uses the `cluster` environment, which carries Slurm plugin 2.8. A Slurm profile in the default environment stops with that instruction
instead of submitting.

```bash
pixi install
pixi run -e default snakefmt --check workflow
pixi run -e default snakemake --lint --configfile config/smoke.yaml
pixi run -e default python -m workflow.scripts.validate_config
pixi run -e default python -m workflow.scripts.validate_config --smoke
pixi run -e default snakemake -n --cores 1 everything --configfile config/smoke.yaml
pixi run -e default snakemake --cores 1 smoke --configfile config/smoke.yaml
pixi run -e default python -m pytest -q workflow/tests
```

`smoke` recomputes the water-v7 paired summary from the committed CSVs and
seals the paper tables that can be built without a search binary. `everything`
is the dry-run of every family at one seed. It does not launch those searches.

`config/config.yaml` leaves `out_root` empty. A search rule then exits 2
instead of writing into the work tree. A profile, or a private config, has to
supply a directory outside the repository for raw archives. Small seals stay
under `results/`, which is gitignored. The committed record is the checksum
and the manifest.

`launch_searches` stays false until a campaign binary is actually configured.
`repro_inputs_ready` stays false until `handoff/anneal-repro-inputs/` is in
the tree. Search cells exit 2 while that flag is false. Committed CSVs are
verified. A board whose hits and PAR-2 match the lock is sealed as
reproduced. Missing CSVs are sealed as absent. They are not measurements.

The public anneal runner is pinned to `https://github.com/HaoZeke/anneal` at
`3381f5763f54a2eba142ac5d7eeed261bae57b28`. `anneal_runner` clones that commit
and builds `lj_cluster_search`. It does not build `water_hexamer` (that
example needs `IRA_LIB_DIR`). Search rules do not call the built binary.

LJ systems, presets, and seed counts live in `config/benchmarks.yaml`. Adding
a system there extends the LJ family without editing the rule. Potentials are
rgpot. A missing binary, reference, or budget exits 2 and writes no seal.

Occupancy stays off unless you pass `--config occupancy_allowed=true` on the
48-core allocation. `mem_mb: 0` on that rule is what omits `--mem`. See
`profiles/README.md`.

Cluster jobs:

```bash
pixi run -e cluster -- snakemake --profile profiles/elja --configfile config/config.yaml smoke
```

Do not submit the occupancy target on the 32-core profile.
