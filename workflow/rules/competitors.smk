rule build_gmin:
    input:
        "workflow/lj_csm/build_gmin.sh",
        "workflow/lj_csm/gmin_run_one.py",
        "workflow/lj_csm/gmin/lj75/data",
    output:
        f"{RESULTS}/bin/GMIN",
    log:
        f"{RESULTS}/logs/build/gmin.log",
    resources:
        mem_mb=4000,
        runtime=240,
    run:
        shell("bash workflow/lj_csm/build_gmin.sh {output} > {log} 2>&1")


rule competitor_cell:
    input:
        code="workflow/scripts/cells.py",
        binary=lambda wildcards: (
            f"{RESULTS}/bin/GMIN"
            if wildcards.method == "gmin"
            else "workflow/scripts/competitor_v45.py"
            if wildcards.method in {"ase_mh", "agox"}
            else "workflow/scripts/cells.py"
        ),
        data=lambda wildcards: (
            "workflow/lj_csm/gmin/lj75/data"
            if wildcards.method == "gmin"
            and wildcards.system == "lj75"
            and 1 <= int(wildcards.seed) <= 200
            else "workflow/scripts/cells.py"
        ),
        references=lambda wildcards: (
            ["provenance/v45/water-references.json"]
            if str(wildcards.system).startswith("h2o6_")
            else []
        ),
    output:
        sha256=f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/competitors/{{method}}/{{system}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/competitors/{{method}}/{{system}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        method=COMPETITOR_RE,
        system=COMPETITOR_SYSTEM_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=1440,
    params:
        configs=CONFIG_ARGS,
        launch=LAUNCH_CONFIG,
    run:
        shell(
            "python -m workflow.scripts.cells --family competitor"
            " --method {wildcards.method} --system {wildcards.system} --seed {wildcards.seed}"
            " --binary {input.binary}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} {params.launch} > {log} 2>&1"
        )


rule competitor_v45_gmin:
    input:
        expand(
            f"{RESULTS}/competitors/gmin/lj38/seed-{{seed}}/status.json",
            seed=list(range(2000, 2072)),
        ),
        expand(
            f"{RESULTS}/competitors/gmin/lj98/seed-{{seed}}/status.json",
            seed=list(range(2000, 2048)),
        ),
        "workflow/scripts/competitor_v45_summary.py",
    output:
        f"{RESULTS}/competitors/v45/gmin-summary.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.competitor_v45_summary --method gmin --summary {output}"


rule competitor_v45_env:
    output:
        hardware="provenance/v45/hardware.json",
        environment="provenance/v45/ENVIRONMENT.txt",
    resources:
        mem_mb=2000,
        runtime=10,
    shell:
        "python -m workflow.scripts.competitor_v45_env --hardware {output.hardware} --environment {output.environment}"


rule competitor_v45_water_ref:
    input:
        "provenance/v45/hardware.json",
        "provenance/v45/ENVIRONMENT.txt",
        "workflow/molecular/isomers/gfn2/prism.xyz",
        "workflow/molecular/isomers/gfn2/cage.xyz",
        "workflow/molecular/isomers/gfn2/book.xyz",
        "workflow/scripts/competitor_v45_water_ref.py",
    output:
        "provenance/v45/water-references.json",
    resources:
        mem_mb=8000,
        runtime=120,
    shell:
        "python -m workflow.scripts.competitor_v45_water_ref --out {output}"


rule competitor_v45_petmad_summary:
    input:
        expand(
            f"{RESULTS}/competitors/{{method}}/h2o6_petmad/seed-{{seed}}/status.json",
            method=["ase_mh", "agox"],
            seed=list(range(0, 32)),
        ),
        "workflow/scripts/competitor_v45_summary.py",
    output:
        f"{RESULTS}/competitors/v45/petmad-summary.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.competitor_v45_summary"
        " --method ase_mh --method agox --system h2o6_petmad"
        " --summary {output}"


rule competitor_v45_water_summary:
    input:
        expand(
            f"{RESULTS}/competitors/{{method}}/{{system}}/seed-{{seed}}/status.json",
            method=["ase_mh", "agox"],
            system=["h2o6_pbe", "h2o6_petmad"],
            seed=list(range(0, 32)),
        ),
        "workflow/scripts/competitor_v45_summary.py",
    output:
        f"{RESULTS}/competitors/v45/water-summary.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.competitor_v45_summary"
        " --method ase_mh --method agox"
        " --system h2o6_pbe --system h2o6_petmad"
        " --summary {output}"


rule competitor_v45_summary:
    input:
        expand(
            f"{RESULTS}/competitors/{{method}}/lj38/seed-{{seed}}/status.json",
            method=["gmin", "ase_mh", "agox"],
            seed=list(range(2000, 2072)),
        ),
        expand(
            f"{RESULTS}/competitors/{{method}}/lj98/seed-{{seed}}/status.json",
            method=["gmin", "ase_mh", "agox"],
            seed=list(range(2000, 2048)),
        ),
        "workflow/scripts/competitor_v45_summary.py",
    output:
        summary=f"{RESULTS}/competitors/v45/summary.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.competitor_v45_summary --summary {output.summary}"


rule competitor_v45_gaps:
    output:
        "provenance/v45/CANNOT-RUN.md",
    resources:
        mem_mb=500,
        runtime=5,
    shell:
        "python -m workflow.scripts.competitor_v45_gaps --out {output}"
