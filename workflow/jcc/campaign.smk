# JCC ensemble campaigns as rules, driven through the host profile.
#
# The ensemble runner scripts stay the execution unit; these rules own
# submission, environment, logging, retries, and provenance, which the
# hand-rolled sbatch clones kept getting wrong (a stale SOURCE_COMMIT
# stamp survives a sed pipeline; it does not survive a rule that writes
# it from config every run).
#
# A mechanism probe is a pair of arms identical in everything except
# one environment flag, at full campaign budget:
#
#     snakemake --profile profiles/elja -s workflow/jcc/campaign.smk \
#         --config commit=<full-sha> mechanism=CATALOG_HISTO_SCREEN \
#         campaign=histo-2026 ensembles=4 budget=4000000 -- probe_verdict
#
# Every ensemble writes under results of the per-arm campaign name
# <campaign>-on / <campaign>-off, so the paired analyzer reads the two
# arms exactly as it reads shared/control.

import os
import sys

COMMIT = config["commit"]
MECHANISM = config.get("mechanism", "CATALOG_HISTO_SCREEN")
CAMPAIGN = config.get("campaign", "mech-probe")
ENSEMBLES = int(config.get("ensembles", 4))
BUDGET = int(config.get("budget", 4_000_000))
SYSTEM = int(config.get("system", 75))
HOME = os.environ["HOME"]
TREE = config.get("tree", f"{HOME}/anneal-build/anneal")
OUT_ROOT = config.get("out_root", f"{HOME}/ljwork/jcc")
QUALIFIER_PYTHON = config.get(
    "qualifier_python", os.environ.get("JCC_QUALIFIER_PYTHON", sys.executable)
)
SEED_BASE = int(config.get("seed_base", 500000))

ARMS = {"on": "1", "off": ""}


def sealed(arm, index):
    # A sentinel beside the ensemble tree, not inside it: snakemake
    # pre-creates output directories and the ensemble runner refuses to
    # start into one that already exists.
    return (
        f"{OUT_ROOT}/{CAMPAIGN}-{arm}/lj{SYSTEM}/seals/"
        f"lj{SYSTEM}-shared-{index:04d}.sealed"
    )


rule probe_all:
    input:
        [sealed(arm, i) for arm in ARMS for i in range(ENSEMBLES)],


localrules:
    probe_verdict,


rule probe_verdict:
    input:
        seals=[sealed(arm, i) for arm in ARMS for i in range(ENSEMBLES)],
    output:
        f"results_jcc/{CAMPAIGN}/verdict.txt",
    shell:
        r"""
        mkdir -p $(dirname {output})
        {{
        echo "campaign {CAMPAIGN} commit {COMMIT} mechanism {MECHANISM}"
        for arm in on off; do
            echo "arm $arm:"
            for d in {OUT_ROOT}/{CAMPAIGN}-$arm/lj{SYSTEM}/shared/lj{SYSTEM}-shared-0*; do
                best=$(grep -hoE 'deepest -[0-9.]+' $d/workers/replica-*.out \
                    | sort -t' ' -k2 -g | head -1)
                fired=$(grep -hc histo $d/traces/replica-*.jsonl \
                    | paste -sd, -)
                echo "  $(basename $d) $best mech_slices:$fired"
            done
        done
        }} > {output}
        cat {output}
        """


rule ensemble:
    output:
        "{out_root}/{campaign}-{arm}/lj{system}/seals/lj{system}-shared-{index}.sealed",
    wildcard_constraints:
        arm="on|off",
        system=r"\d+",
        index=r"\d{4}",
    resources:
        slurm_partition="s-normal",
        slurm_account="chem-ui",
        runtime=2880,
        cpus_per_task=5,
        mem_mb=16000,
    params:
        flag=lambda wildcards: ARMS[wildcards.arm],
        ensemble_index=lambda wildcards: int(wildcards.index),
    shell:
        r"""
        set -euo pipefail
        printf '%s\n' {COMMIT} > {TREE}/SOURCE_COMMIT
        export LJ_ROOT={TREE}
        export LJ_OUT={wildcards.out_root}
        export ANNEAL_REPRO_ROOT=$(pwd)
        export CATALOG_CAMPAIGN={wildcards.campaign}-{wildcards.arm}
        export SEED_OFFSET_BASE={SEED_BASE}
        export JCC_QUALIFIER_PYTHON={QUALIFIER_PYTHON}
        if [ -n "{params.flag}" ]; then export {MECHANISM}={params.flag}; fi
        RADIUS=$({QUALIFIER_PYTHON} workflow/jcc/read_census_radius.py \
            results_jcc/calibration/lj{wildcards.system}.json)
        ENSEMBLE_DIR={wildcards.out_root}/{wildcards.campaign}-{wildcards.arm}/lj{wildcards.system}/shared/lj{wildcards.system}-shared-{wildcards.index}
        rmdir "$ENSEMBLE_DIR" 2>/dev/null || true
        {TREE}/scripts/elja_jcc_lj_ensemble.sh \
            {wildcards.system} {BUDGET} shared {params.ensemble_index} "$RADIUS"
        test -f "$ENSEMBLE_DIR/TERMINAL_OK"
        """
