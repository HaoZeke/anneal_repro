rule competitor_cell:
    input:
        "workflow/scripts/cells.py",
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
    run:
        shell(
            "python -m workflow.scripts.cells --family competitor"
            " --method {wildcards.method} --system {wildcards.system} --seed {wildcards.seed}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )
