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
