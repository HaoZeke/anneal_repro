# Occupancy ensembles as Snakemake rules, driven through the host profile.
#
#     snakemake --profile profiles/elja -s workflow/jcc/occupancy.smk \
#         --config commit=<full-sha> occupancy
#
# One rule is one talking ensemble. Resources live in the profile, not
# in the anneal runner. QCG-PilotJob counts SLURM_TASKS_PER_NODE, so
# the allocation is one node of 48 tasks at one core each. The 48
# replicas fill those tasks. The coordinator is a local process of the
# pilot, not a 49th exclusive core.

import os

COMMIT = config["commit"]
HOME = os.environ["HOME"]
TREE = config.get("tree", f"{HOME}/anneal-occ-brains")
OUT_ROOT = config.get("out_root", f"{HOME}/ljwork/jcc")
CALIB = config.get("calib", f"{HOME}/anneal_repro/results_jcc/calibration")
ENSEMBLE = int(config.get("ensemble", 0))

SYSTEMS = {
    38: {"budget": 400_000, "seed_base": 2_000_000},
    75: {"budget": 4_000_000, "seed_base": 2_100_000},
    98: {"budget": 4_000_000, "seed_base": 2_200_000},
}


def seal(n):
    return (
        f"{OUT_ROOT}/lj{n}-occ-repro/lj{n}/seals/"
        f"lj{n}-shared-{ENSEMBLE:04d}.sealed"
    )


rule occupancy:
    input:
        [seal(n) for n in SYSTEMS],


localrules:
    occupancy,


rule occupancy_ensemble:
    output:
        "{out_root}/lj{n}-occ-repro/lj{n}/seals/lj{n}-shared-{index}.sealed",
    wildcard_constraints:
        n="38|75|98",
        index=r"\d{4}",
    resources:
        slurm_partition="48cpu_192mem",
        slurm_account="chem-ui",
        runtime=lambda wildcards: 2880 if wildcards.n == "38" else 5760,
        nodes=1,
        tasks=48,
        cpus_per_task=1,
        # 0: do not send --mem. The profile default is 8G.
        mem_mb=0,
        slurm_extra="--hint=nomultithread",
    params:
        budget=lambda wildcards: SYSTEMS[int(wildcards.n)]["budget"],
        seed_base=lambda wildcards: SYSTEMS[int(wildcards.n)]["seed_base"],
        ensemble_index=lambda wildcards: int(wildcards.index),
    shell:
        r"""
        set -euo pipefail
        printf '%s\n' {COMMIT} > {TREE}/SOURCE_COMMIT
        export LJ_ROOT={TREE}
        export LJ_BIN={TREE}/target/release/examples/lj_cluster_search
        export CATALOG_SERVER_BIN={TREE}/target/release/examples/catalog_server
        export JCC_SOURCE_COMMIT_FILE={TREE}/SOURCE_COMMIT
        export LJ_OUT={wildcards.out_root}
        export ANNEAL_REPRO_ROOT={HOME}/anneal_repro
        export CATALOG_CAMPAIGN=lj{wildcards.n}-occ-repro
        export CATALOG_REPLICAS=48
        export CATALOG_WAVE=48
        export CATALOG_SLICE=500
        export CATALOG_POPULATION_INTERVAL=50000
        export CATALOG_MAX_HOPS=60000
        export CATALOG_MIN_FAMILIES=2
        export CATALOG_SHARED_BIAS=1
        export SEED_OFFSET_BASE={params.seed_base}
        export IRA_LIB_DIR=${{IRA_LIB_DIR:-$HOME/ira/lib}}
        export LD_LIBRARY_PATH="${{IRA_LIB_DIR}}:${{LD_LIBRARY_PATH:-}}"
        RADIUS=$(python3 -c "import json; print(json.load(open('{CALIB}/lj{wildcards.n}.json'))['census_radius'])")
        ENSEMBLE_DIR={wildcards.out_root}/lj{wildcards.n}-occ-repro/lj{wildcards.n}/shared/lj{wildcards.n}-shared-{wildcards.index}
        if [ -d "$ENSEMBLE_DIR/state" ] && [ -n "$(ls -A "$ENSEMBLE_DIR/state" 2>/dev/null)" ]; then
          echo "ensemble journal already exists: $ENSEMBLE_DIR/state" >&2
          echo "bump --config ensemble= to a free index" >&2
          exit 2
        fi
        mkdir -p "$(dirname "$ENSEMBLE_DIR")"
        # The gate is a smoke run, not a grep for sentences in the
        # release binary: grepping asserted that particular strings
        # survived into the text, so every rename upstream broke it and
        # every fix was a rename chase, and it could not tell a binary
        # that runs from one that cannot resolve libira.
        "$LJ_BIN" 13 200 1 rec >"$ENSEMBLE_DIR.smoke.out" 2>"$ENSEMBLE_DIR.smoke.err"
        python workflow/scripts/occupancy_pilot.py \
            --binary "$LJ_BIN" \
            --server "$CATALOG_SERVER_BIN" \
            --replica-script "$ANNEAL_REPRO_ROOT/workflow/scripts/occupancy_replica.sh" \
            --out "$ENSEMBLE_DIR" \
            --campaign "$CATALOG_CAMPAIGN" \
            --ensemble lj{wildcards.n}-shared-{wildcards.index} \
            --n-points {wildcards.n} \
            --replicas "$CATALOG_REPLICAS" \
            --wave "$CATALOG_WAVE" \
            --budget $(( {params.budget} * CATALOG_REPLICAS )) \
            --per-replica {params.budget} \
            --census-radius "$RADIUS" \
            --seed-base {params.seed_base}
        test -f "$ENSEMBLE_DIR/TERMINAL_OK"
        mkdir -p $(dirname {output})
        touch {output}
        """
