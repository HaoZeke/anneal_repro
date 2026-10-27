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

The LJ pin is the `commit` field of `anneal/.gitrepo`
(`36086e988c5a71c156ffcbde152bf321a6f5ef25` on `fix/lj-csm-move`). YAML
does not restate it. `lj_cell` builds `lj_board` from that tree.
`calls_to_hit` is the force-call count at the first crossing of the hit
threshold. `build_gmin` compiles OptBench `wales-27058.tar.bz2` with Ubuntu
gfortran 13.3.0. `build_water_env` builds tblite
`fa8a4416`, CREST `af7eb992` as a shared meson stub, and `water_hexamer`
from the workspace anneal pin `36086e98` plus `water-36086.patch`. That
patch reads `WATER_START_XYZ` as absolute coordinates and adds the
opt-in `876a2d92` answer polish. Unset, the search is the `36086e98`
search. `crest-ancopt-format.patch` inserts the commas gfortran 14
requires in the ancopt and rfo progress formats. CREST's own CI tests
GNU Fortran 11 and 12, which accept that Fortran. The water stack is a
new environment: this image has conda-forge gfortran 14.3.0 and rustc
1.88.0. The scored start `e03358dd` is not in the handoff and cannot be
recovered. Both arms use `water-v10.xyz`. The isomer gate is half the
minimum inter-reference IRA RMSD of the GFN2 relaxations on this tblite,
and both arms use the value the binary prints.
`molecular.water_campaign` is `independent`: default and polish seeds
0-95, one search each, both paired with CREST run i. Wilson intervals
use those 96 trials. Each anneal arm has an exact McNemar test on the
hit pairs and a Newcombe 1998 method 10 interval for the hit-rate
difference, anneal minus CREST. `water_budget` charges the polish,
including CREST `--opt extreme`, against the 4000-call budget and also
polishes each CREST trajectory's lowest-Epot frame with the same
post-step. The v7 windows repeat seeds 0-31 and stay a legacy check. A
window there changes the time slot. Anneal's seed, start, and budget
stay put, so the hit repeats. CREST draws OS entropy on every run.

`lj_hit_scoring` is separate from `lj_cell`. It builds `paper_controls` from
`workflow/lj_hit_scoring/66f64a69.patch` on the vendored `36086e98` tree,
with `PAPER_ONE_SEED` so each cell is one seed. LJ38 is seeds 2000-2071 at
400000 force calls. LJ75 is seeds 2000-2047 at 4000000. Presets are
`recommended` and `derived`, one thread. The comparison log is
`resources/anneal-hit-scoring-v1/lj/`. The run on this host matches those
logs on every seed. That driver is `paper_controls`, whose relaxation
closure does not apply the preset's two-phase surface. The 200-seed
`lj_cell` headline is the preset search and stays under half of GMIN.
The field table is in `docs/PORT-STATUS.md`. `water_66` is the
same anneal tip for the independent water sample: the default arm, then
the external polish with its measured cost held inside the 4000-call
budget. `d40f9f8f` repacks the water start, so that sample was rerun.
Neither rule rewrites the `36086e98` seals. The measured hits, McNemar
tests, and Newcombe intervals are in `docs/PORT-STATUS.md`.

LJ systems, presets, and seed counts live in `config/benchmarks.yaml`. Adding
a system there extends the LJ family without editing the rule. Potentials are
rgpot. A missing binary, reference, or budget exits 2 and writes no seal.
`lj_trace` seals one LJ38 seed at budget 400000 for each preset, with the
sink on and off. `entropy_t` is the per-seed occupancy-temperature grid at
the paper budgets. LJ75 in that grid is 48 seeds, not the 200-seed `lj_cell`.
Smoke leaves both out of `paper_tables`. The paper config builds the figures
from their seals.

Occupancy stays off unless you pass `--config occupancy_allowed=true` on the
48-core allocation. `mem_mb: 0` on that rule is what omits `--mem`. See
`profiles/README.md`.

Cluster jobs:

```bash
pixi run -e cluster -- snakemake --profile profiles/elja --configfile config/config.yaml smoke
```

Do not submit the occupancy target on the 32-core profile.
