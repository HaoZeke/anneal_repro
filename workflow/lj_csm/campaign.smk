# Lennard-Jones continuous-symmetry boards for the vendored anneal snapshot.
#
#     snakemake --cores 7 -s workflow/lj_csm/campaign.smk \
#         --configfile config/lj_csm.yaml
#
# Each seed is one process and one thread, through cluster_search::search
# (lj_board) or through workflow/lj_csm/gmin_run_one.py. Raw rows stay under results/
# and are zstd-compressed there. The sealed directory is what is committed.


configfile: "config/lj_csm.yaml"


import sys
from pathlib import Path

_root = Path.cwd()
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from workflow.scripts.vendor_pin import commit_from_gitrepo

RAW = config["raw_dir"]
SEALED = config["sealed_dir"]
SPECS = config["campaigns"]
ARMS = config["arms"]
GMIN = config["gmin"]
# One pin: anneal/.gitrepo. This file does not declare a second commit.
COMMIT = commit_from_gitrepo(open("anneal/.gitrepo", encoding="utf-8").read())
PAPER_CPU = int(config["paper_cpu_model"])


def _anneal_names():
    return [f"{system}-{arm}" for system in SPECS for arm in ARMS]


def _seed_files(wildcards):
    spec = SPECS[wildcards.system]
    files = []
    for seed in range(int(spec["seed_first"]), int(spec["seed_last"]) + 1):
        base = f"{RAW}/{wildcards.system}-{wildcards.arm}/seeds/{seed}"
        files.extend((base + ".csv", base + ".hw.json"))
    return files


def _gmin_files(wildcards):
    files = []
    for index in range(int(GMIN["start_first"]), int(GMIN["start_last"]) + 1):
        base = f"{RAW}/{GMIN['name']}/seeds/{index}"
        files.extend((base + ".csv", base + ".hw.json"))
    return files


rule campaign:
    input:
        f"{SEALED}/SHA256SUMS",


localrules:
    seal_anneal,
    seal_gmin,
    seal_audit,


rule seal_audit:
    input:
        expand(SEALED + "/{name}/SHA256SUMS", name=_anneal_names() + [GMIN["name"]]),
    output:
        SEALED + "/SHA256SUMS",
    shell:
        f"python3 -m workflow.lj_csm.seal_audit --sealed {SEALED}"


rule seal_anneal:
    input:
        _seed_files,
    output:
        SEALED + "/{system}-{arm}/SHA256SUMS",
    wildcard_constraints:
        system="lj38|lj55|lj75|lj98",
        arm="derived|recommended",
    params:
        spec=lambda wildcards: SPECS[wildcards.system],
        raw=RAW,
        sealed=SEALED,
        commit=COMMIT,
        paper=PAPER_CPU,
        wales=config["wales_tarball_sha256"],
    shell:
        r"""
        set -euo pipefail
        export PATH="/usr/local/cargo/bin:${{PATH:-}}"
        export RUSTUP_HOME="${{RUSTUP_HOME:-/usr/local/rustup}}"
        export CARGO_HOME="${{CARGO_HOME:-/usr/local/cargo}}"
        rustc_ver=$(rustc --version)
        python3 -m workflow.lj_csm.seal_campaign \
            --name {wildcards.system}-{wildcards.arm} \
            --kind anneal \
            --arm {wildcards.arm} \
            --n-atoms {params.spec[n]} \
            --budget {params.spec[budget]} \
            --reference {params.spec[reference]} \
            --first {params.spec[seed_first]} \
            --last {params.spec[seed_last]} \
            --raw {params.raw}/{wildcards.system}-{wildcards.arm} \
            --sealed {params.sealed}/{wildcards.system}-{wildcards.arm} \
            --archive {params.raw}/{wildcards.system}-{wildcards.arm}.tar.zst \
            --saddle campaign_sources/saddle-da7f9422/{wildcards.system}-{wildcards.arm}-seeds-{params.spec[seed_first]}-{params.spec[seed_last]}.csv \
            --anneal-commit {params.commit} \
            --paper-cpu-model {params.paper} \
            --rustc "$rustc_ver" \
            --wales-sha256 {params.wales}
        """


rule seal_gmin:
    input:
        _gmin_files,
    output:
        SEALED + "/" + GMIN["name"] + "/SHA256SUMS",
    params:
        name=GMIN["name"],
        n=GMIN["n"],
        budget=GMIN["budget"],
        reference=GMIN["reference"],
        first=GMIN["start_first"],
        last=GMIN["start_last"],
        saddle=GMIN["saddle"],
        wales=config["wales_tarball_sha256"],
    shell:
        r"""
        set -euo pipefail
        gfortran_ver=$(gfortran --version | head -1)
        python3 -m workflow.lj_csm.seal_campaign \
            --name {params.name} \
            --kind gmin \
            --arm sym \
            --n-atoms {params.n} \
            --budget {params.budget} \
            --reference {params.reference} \
            --first {params.first} \
            --last {params.last} \
            --raw """
        + RAW
        + "/"
        + GMIN["name"]
        + r""" \
            --sealed """
        + SEALED
        + "/"
        + GMIN["name"]
        + r""" \
            --archive """
        + RAW
        + "/"
        + GMIN["name"]
        + r""".tar.zst \
            --saddle {params.saddle} \
            --anneal-commit """
        + COMMIT
        + r""" \
            --paper-cpu-model """
        + str(PAPER_CPU)
        + r""" \
            --gfortran "$gfortran_ver" \
            --wales-sha256 {params.wales}
        """


rule build_lj_board:
    input:
        "anneal/.gitrepo",
        "anneal/Cargo.toml",
        "anneal/Cargo.lock",
        "workflow/lj_csm/lj_board.rs",
        "workflow/lj_csm/build_lj_board.sh",
    output:
        RAW + "/bin/lj_board",
    shell:
        "bash workflow/lj_csm/build_lj_board.sh {output}"


rule build_gmin:
    input:
        "workflow/lj_csm/build_gmin.sh",
        "workflow/lj_csm/gmin_run_one.py",
    output:
        RAW + "/bin/GMIN",
    shell:
        "bash workflow/lj_csm/build_gmin.sh {output}"


rule lj_seed:
    input:
        binary=RAW + "/bin/lj_board",
    output:
        csv=RAW + "/{system}-{arm}/seeds/{seed}.csv",
        hw=RAW + "/{system}-{arm}/seeds/{seed}.hw.json",
    wildcard_constraints:
        system="lj38|lj55|lj75|lj98",
        arm="derived|recommended",
        seed=r"\d+",
    threads: 1
    params:
        spec=lambda wildcards: SPECS[wildcards.system],
        paper=PAPER_CPU,
    shell:
        """
        python3 -m workflow.lj_csm.run_seed \
            --binary {input.binary} \
            --n {params.spec[n]} \
            --arm {wildcards.arm} \
            --seed {wildcards.seed} \
            --budget {params.spec[budget]} \
            --csv {output.csv} \
            --hw {output.hw} \
            --paper-cpu-model {params.paper}
        """


rule gmin_start:
    input:
        binary=RAW + "/bin/GMIN",
        script="workflow/lj_csm/gmin_run_one.py",
        data=GMIN["data"],
    output:
        csv=RAW + "/" + GMIN["name"] + "/seeds/{index}.csv",
        hw=RAW + "/" + GMIN["name"] + "/seeds/{index}.hw.json",
    wildcard_constraints:
        index=r"\d+",
    threads: 1
    params:
        tag=GMIN["tag"],
        n=GMIN["n"],
        budget=GMIN["budget"],
        coords=GMIN["coords"],
        paper_cpu_model=PAPER_CPU,
    shell:
        """
        test -x "<tmp>/gmin-2014/wales/GMIN/bin/GMIN"
        python3 -m workflow.lj_csm.run_gmin_start \
            --script {input.script} \
            --tag {params.tag} \
            --n {params.n} \
            --index {wildcards.index} \
            --budget {params.budget} \
            --data {input.data} \
            --coords {params.coords}/coords.{wildcards.index} \
            --csv {output.csv} \
            --hw {output.hw} \
            --paper-cpu-model {params.paper_cpu_model}
        """
