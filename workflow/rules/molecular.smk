rule water_anneal:
    input:
        "workflow/scripts/cells.py",
    output:
        sha256=f"{RESULTS}/molecular/{{system}}/anneal/ensemble-{{ensemble}}/SHA256SUMS",
        terminal=f"{RESULTS}/molecular/{{system}}/anneal/ensemble-{{ensemble}}/TERMINAL_OK",
        hw=f"{RESULTS}/molecular/{{system}}/anneal/ensemble-{{ensemble}}/hw.json",
        archive=f"{RESULTS}/molecular/{{system}}/anneal/ensemble-{{ensemble}}/archive.sha256",
        status=f"{RESULTS}/molecular/{{system}}/anneal/ensemble-{{ensemble}}/status.json",
    log:
        f"{RESULTS}/logs/molecular/{{system}}/anneal/ensemble-{{ensemble}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/molecular/{{system}}/anneal/ensemble-{{ensemble}}.jsonl"
    wildcard_constraints:
        system=MOLECULAR_RE,
        ensemble=r"\d{4}",
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family water_anneal"
            " --system {wildcards.system} --ensemble {wildcards.ensemble}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )


rule water_crest:
    input:
        "workflow/scripts/cells.py",
    output:
        sha256=f"{RESULTS}/molecular/{{system}}/crest/ensemble-{{ensemble}}/SHA256SUMS",
        terminal=f"{RESULTS}/molecular/{{system}}/crest/ensemble-{{ensemble}}/TERMINAL_OK",
        hw=f"{RESULTS}/molecular/{{system}}/crest/ensemble-{{ensemble}}/hw.json",
        archive=f"{RESULTS}/molecular/{{system}}/crest/ensemble-{{ensemble}}/archive.sha256",
        status=f"{RESULTS}/molecular/{{system}}/crest/ensemble-{{ensemble}}/status.json",
    log:
        f"{RESULTS}/logs/molecular/{{system}}/crest/ensemble-{{ensemble}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/molecular/{{system}}/crest/ensemble-{{ensemble}}.jsonl"
    wildcard_constraints:
        system=MOLECULAR_RE,
        ensemble=r"\d{4}",
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family water_crest"
            " --system {wildcards.system} --ensemble {wildcards.ensemble}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )
