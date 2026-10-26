# Running the reproduction

The workflow is Snakemake 9.20 or newer, and older than 10. Install it with
Pixi. The default environment lints and runs local jobs. Cluster submission
uses the `cluster` environment, which is the one that carries the Slurm plugin.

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
Committed CSVs are verified. Missing CSVs are sealed as absent. They are not
measurements.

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
