rule morse_cell:
    input:
        "workflow/scripts/cells.py",
    output:
        sha256=f"{RESULTS}/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/morse/rho-{{rho}}/n{{size}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        rho=MORSE_RHO_RE,
        size=MORSE_SIZE_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=1440,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family morse"
            " --rho {wildcards.rho} --size {wildcards.size} --seed {wildcards.seed}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )
