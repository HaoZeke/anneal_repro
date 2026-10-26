rule surface_cell:
    input:
        code="workflow/scripts/cells.py",
        con=surface_con,
    output:
        sha256=f"{RESULTS}/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/surfaces/{{slab}}/{{adsorbate}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        slab=SURFACE_SLAB_RE,
        adsorbate=SURFACE_ADSORBATE_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=1440,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family surface"
            " --slab {wildcards.slab} --adsorbate {wildcards.adsorbate}"
            " --con {input.con} --seed {wildcards.seed}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )
