rule build_water_env:
    input:
        "workflow/molecular/build_water_env.sh",
        "workflow/molecular/crest-tblite-link.patch",
        "workflow/molecular/rgpot_tblite.c",
        "workflow/molecular/ira-82f278c6.patch",
        "workflow/molecular/water-start.patch",
        "workflow/molecular/water-v10.xyz",
    output:
        crest=f"{RESULTS}/water-env/bin/crest",
        anneal=f"{RESULTS}/water-env/bin/water_hexamer",
        sums=f"{RESULTS}/water-env/SHA256SUMS",
        note=f"{RESULTS}/water-env/ENVIRONMENT.txt",
    log:
        f"{RESULTS}/logs/build/water-env.log",
    resources:
        mem_mb=8000,
        runtime=240,
    run:
        shell(
            "bash workflow/molecular/build_water_env.sh {RESULTS}/water-env > {log} 2>&1"
        )


rule water_anneal:
    input:
        code="workflow/scripts/cells.py",
        binary=f"{RESULTS}/water-env/bin/water_hexamer",
        note=f"{RESULTS}/water-env/ENVIRONMENT.txt",
        xyz="workflow/molecular/water-v10.xyz",
        prism="workflow/molecular/isomers/gfn2/prism.xyz",
        cage="workflow/molecular/isomers/gfn2/cage.xyz",
        book="workflow/molecular/isomers/gfn2/book.xyz",
        cyclic="workflow/molecular/isomers/gfn2/cyclic-chair.xyz",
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
        launch=LAUNCH_CONFIG,
    run:
        shell(
            "python -m workflow.scripts.cells --family water_anneal"
            " --system {wildcards.system} --ensemble {wildcards.ensemble}"
            " --binary {input.binary}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} {params.launch} > {log} 2>&1"
        )


rule water_crest:
    input:
        code="workflow/scripts/cells.py",
        binary=f"{RESULTS}/water-env/bin/crest",
        anneal=f"{RESULTS}/water-env/bin/water_hexamer",
        note=f"{RESULTS}/water-env/ENVIRONMENT.txt",
        xyz="workflow/molecular/water-v10.xyz",
        prism="workflow/molecular/isomers/gfn2/prism.xyz",
        cage="workflow/molecular/isomers/gfn2/cage.xyz",
        book="workflow/molecular/isomers/gfn2/book.xyz",
        cyclic="workflow/molecular/isomers/gfn2/cyclic-chair.xyz",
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
        launch=LAUNCH_CONFIG,
    run:
        shell(
            "python -m workflow.scripts.cells --family water_crest"
            " --system {wildcards.system} --ensemble {wildcards.ensemble}"
            " --binary {input.binary}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} {params.launch} > {log} 2>&1"
        )


rule water_fair:
    input:
        expand(
            f"{RESULTS}/molecular/h2o6/{{arm}}/ensemble-{{ensemble}}/status.json",
            arm=["anneal", "crest"],
            ensemble=[f"{seed:04d}" for seed in range(32)],
        ),
        "workflow/scripts/water_fair_summary.py",
        "workflow/scripts/cells.py",
    output:
        summary=f"{RESULTS}/molecular/h2o6/fair-summary.json",
        hardware=f"{RESULTS}/molecular/h2o6/hardware.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.water_fair_summary"
        " --root {RESULTS}/molecular/h2o6"
        " --summary {output.summary}"
        " --hardware {output.hardware}"
