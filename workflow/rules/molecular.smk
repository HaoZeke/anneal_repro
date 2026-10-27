# Hexamer head-to-head. PORT-PLAN section 5.3 names molecular_cluster.rs
# and the h2o2, h2o4, h2o6, and cuh2 energies. Those drivers are not in
# the recovered tree. This module is the measured campaign: water_hexamer,
# gfn2 good_turing, seeds 0-31, three sequential windows, one IRA gate.
# threads is 1 so Snakemake does not export a larger OMP_NUM_THREADS.
# The launcher pins CPUs 0-7 and sets OMP to 1 itself.
# A missing or non-executable crest_bin exits 2 before any write.


wildcard_constraints:
    window="[123]",


def _previous(wildcards):
    results = config["results_dir"]
    if wildcards.window == "1":
        return f"{results}/hardware-start.json"
    previous = int(wildcards.window) - 1
    return f"{results}/window{previous}/TERMINAL_OK"


rule water_hardware_start:
    output:
        f"{config['results_dir']}/hardware-start.json",
    threads: 1
    shell:
        """
        set -euo pipefail
        dest="{config[out_root]}/campaign/hardware-start.json"
        mkdir -p "$(dirname "$dest")"
        python3 workflow/scripts/hardware.py "$dest" start
        cp "$dest" {output}
        """


rule water_hexamer_window:
    input:
        previous=_previous,
        start=config["water"]["start_xyz"],
    output:
        default=f"{config['results_dir']}/window{{window}}-anneal-gfn2-good-turing.csv",
        optin=f"{config['results_dir']}/window{{window}}-anneal-witness-tripleton.csv",
        crest=f"{config['results_dir']}/window{{window}}-crest-cap4000.csv",
        seal=f"{config['results_dir']}/window{{window}}/TERMINAL_OK",
        hw=f"{config['results_dir']}/window{{window}}/hw.json",
        sums=f"{config['results_dir']}/window{{window}}/SHA256SUMS",
    threads: 1
    resources:
        mem_mb=0,
        runtime=0,
    params:
        raw=lambda wildcards: f"{config['out_root']}/w{wildcards.window}",
        archive=lambda wildcards: f"{config['out_root']}/archives/window{wildcards.window}.tar.zst",
        publish=lambda wildcards: f"{config['results_dir']}/window{wildcards.window}",
        crest=config["crest_bin"],
        binary=config["water"]["binary"],
        xtb=config["water"]["xtb_engine"],
        isomer=config["water"]["isomer_dir"],
        tblite=config["water"]["tblite_build"],
        ld=config["water"]["ld_library_path"],
        libcrest=config["water"]["libcrest"],
        libtblite=config["water"]["libtblite"],
        libira=config["water"]["libira"],
        commit=config["anneal_commit"],
        budget=config["water"]["budget"],
        seed_span=f"{config['water']['seeds'][0]}-{config['water']['seeds'][-1]}",
    shell:
        """
        set -euo pipefail
        if [[ ! -x "{params.crest}" ]]; then
            echo "crest_bin is missing or not executable" >&2
            exit 2
        fi
        if [[ ! -x "{params.binary}" ]]; then
            echo "water binary is missing or not executable" >&2
            exit 2
        fi
        export WATER_BIN="{params.binary}"
        export CREST_BIN="{params.crest}"
        export RGPOT_XTB_ENGINE="{params.xtb}"
        export WATER_ISOMER_DIR="{params.isomer}"
        export TBLITE_BUILD="{params.tblite}"
        export WATER_LD_LIBRARY_PATH="{params.ld}"
        export WATER_LIBCREST="{params.libcrest}"
        export WATER_LIBTBLITE="{params.libtblite}"
        export WATER_LIBIRA="{params.libira}"
        bash workflow/scripts/run-window.sh "{params.raw}" "{input.start}"
        python3 workflow/scripts/score_water.py anneal "{params.raw}/anneal" {output.default}
        python3 workflow/scripts/score_water.py anneal "{params.raw}/anneal-tripleton" {output.optin}
        python3 workflow/scripts/score_water.py crest "{params.raw}/crest" {output.crest}
        python3 workflow/scripts/seal_job.py \
            --out-dir "{params.raw}" \
            --archive "{params.archive}" \
            --publish "{params.publish}" \
            --config config/water_h2h.yaml \
            --anneal-commit "{params.commit}" \
            --seed "{params.seed_span}" \
            --budget "{params.budget}" \
            --system h2o6 \
            --method gfn2-good-turing \
            --mechanism ira-gate \
            --mem-mb "{resources.mem_mb}" \
            --runtime-min "{resources.runtime}"
        test -s {output.seal}
        """


rule water_hardware_end:
    input:
        f"{config['results_dir']}/window3/TERMINAL_OK",
    output:
        f"{config['results_dir']}/hardware-end.json",
    threads: 1
    shell:
        """
        set -euo pipefail
        dest="{config[out_root]}/campaign/hardware-end.json"
        mkdir -p "$(dirname "$dest")"
        python3 workflow/scripts/hardware.py "$dest" end
        cp "$dest" {output}
        """


rule water_paired_bootstrap:
    input:
        f"{config['results_dir']}/window1-anneal-gfn2-good-turing.csv",
        f"{config['results_dir']}/window2-anneal-gfn2-good-turing.csv",
        f"{config['results_dir']}/window3-anneal-gfn2-good-turing.csv",
        f"{config['results_dir']}/window1-crest-cap4000.csv",
        f"{config['results_dir']}/window2-crest-cap4000.csv",
        f"{config['results_dir']}/window3-crest-cap4000.csv",
        f"{config['results_dir']}/hardware-end.json",
    output:
        f"{config['results_dir']}/analysis.json",
    threads: 1
    shell:
        """
        set -euo pipefail
        python3 workflow/scripts/analyze_water.py "{config[results_dir]}" {output}
        """
