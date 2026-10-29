rule build_water_env:
    input:
        "workflow/molecular/build_water_env.sh",
        "workflow/molecular/crest-tblite-link.patch",
        "workflow/molecular/crest-ancopt-format.patch",
        "workflow/molecular/rgpot_tblite.c",
        "workflow/molecular/ira-82f278c6.patch",
        "workflow/molecular/water-36086.patch",
        "workflow/molecular/water-v10.xyz",
        "anneal/examples/water_hexamer.rs",
        "anneal/src/methods/cluster_hopping.rs",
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


rule water_cell:
    input:
        code="workflow/scripts/cells.py",
        anneal=f"{RESULTS}/water-env/bin/water_hexamer",
        crest=f"{RESULTS}/water-env/bin/crest",
        note=f"{RESULTS}/water-env/ENVIRONMENT.txt",
        xyz="workflow/molecular/water-v10.xyz",
        prism="workflow/molecular/isomers/gfn2/prism.xyz",
        cage="workflow/molecular/isomers/gfn2/cage.xyz",
        book="workflow/molecular/isomers/gfn2/book.xyz",
        cyclic="workflow/molecular/isomers/gfn2/cyclic-chair.xyz",
    output:
        sha256=f"{RESULTS}/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}/SHA256SUMS",
        terminal=f"{RESULTS}/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}/TERMINAL_OK",
        hw=f"{RESULTS}/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}/hw.json",
        archive=f"{RESULTS}/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}/archive.sha256",
        status=f"{RESULTS}/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}/status.json",
    log:
        f"{RESULTS}/logs/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/molecular/{{system}}/{{window}}/{{arm}}/ensemble-{{ensemble}}.jsonl"
    wildcard_constraints:
        system=MOLECULAR_RE,
        window=r"window[123]|independent",
        arm=r"anneal|polish|crest",
        ensemble=r"\d{4}",
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        configs=CONFIG_ARGS,
        launch=LAUNCH_CONFIG,
    run:
        family = "water_crest" if wildcards.arm == "crest" else "water_anneal"
        binary = input.crest if wildcards.arm == "crest" else input.anneal
        shell(
            "python -m workflow.scripts.cells --family {family}"
            " --system {wildcards.system} --window {wildcards.window}"
            " --arm {wildcards.arm} --ensemble {wildcards.ensemble}"
            " --binary {binary}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} {params.launch} > {log} 2>&1"
        )


rule water_fair:
    input:
        expand(
            f"{RESULTS}/molecular/h2o6/{{window}}/{{arm}}/ensemble-{{ensemble}}/status.json",
            window=["window1", "window2", "window3"],
            arm=["anneal", "polish", "crest"],
            ensemble=[f"{seed:04d}" for seed in range(32)],
        ),
        "workflow/scripts/water_fair_summary.py",
        "workflow/scripts/water_v7_summary.py",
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


rule water_independent:
    input:
        expand(
            f"{RESULTS}/molecular/h2o6/independent/{{arm}}/ensemble-{{ensemble}}/status.json",
            arm=["anneal", "polish", "crest"],
            ensemble=[
                f"{seed:04d}"
                for seed in range(int(config["molecular"]["independent_count"]))
            ],
        ),
        "workflow/scripts/water_independent_summary.py",
        "workflow/scripts/water_v7_summary.py",
        "workflow/scripts/cells.py",
    output:
        summary=f"{RESULTS}/molecular/h2o6/independent-summary.json",
        hardware=f"{RESULTS}/molecular/h2o6/independent-hardware.json",
    resources:
        mem_mb=2000,
        runtime=30,
    shell:
        "python -m workflow.scripts.water_independent_summary"
        " --root {RESULTS}/molecular/h2o6/independent"
        " --count {config[molecular][independent_count]}"
        " --summary {output.summary}"
        " --hardware {output.hardware}"


rule water_budget_extend:
    input:
        expand(
            f"{RESULTS}/molecular/h2o6/independent/polish/ensemble-{{seed}}/status.json",
            seed=[f"{seed:04d}" for seed in range(96, 192)],
        ),
        "workflow/scripts/water_budget_campaign.py",
        f"{RESULTS}/water-env/bin/water_hexamer_fair",
        f"{RESULTS}/water-env/bin/crest",
    output:
        expand(
            f"{RESULTS}/molecular/h2o6/independent/polish-fair/ensemble-{{seed}}/status.json",
            seed=[f"{seed:04d}" for seed in range(96, 192)],
        ),
    threads: 8
    resources:
        mem_mb=16000,
        runtime=240,
    shell:
        "python -m workflow.scripts.water_budget_campaign --first 96 --count 96 --kinds fair"


rule water_crest_fair:
    input:
        crest=f"{RESULTS}/water-env/bin/crest",
        polish=f"{RESULTS}/water-env/bin/water_hexamer_crest_fair",
        xyz="workflow/molecular/water-v10.xyz",
        script="workflow/scripts/water_crest_fair.py",
        plain=expand(
            f"{RESULTS}/molecular/h2o6/independent/crest/ensemble-{{seed}}/status.json",
            seed=[f"{seed:04d}" for seed in range(192)],
        ),
        fair=expand(
            f"{RESULTS}/molecular/h2o6/independent/polish-fair/ensemble-{{seed}}/status.json",
            seed=[f"{seed:04d}" for seed in range(192)],
        ),
    output:
        summary=f"{RESULTS}/molecular/h2o6/crest-fair/summary.json",
        sums=f"{RESULTS}/molecular/h2o6/crest-fair/SHA256SUMS",
        terminal=f"{RESULTS}/molecular/h2o6/crest-fair/TERMINAL_OK",
        provenance=f"{RESULTS}/molecular/h2o6/crest-fair/PROVENANCE",
        supplement=f"{RESULTS}/molecular/h2o6/crest-fair/PROVENANCE-supplement.json",
    threads: 8
    resources:
        mem_mb=16000,
        runtime=240,
    shell:
        "python -m workflow.scripts.water_crest_fair"


rule water_v45_summary:
    input:
        expand(
            f"{RESULTS}/molecular/h2o6/independent/anneal/ensemble-{{seed}}/status.json",
            seed=[f"{seed:04d}" for seed in range(192)],
        ),
        f"{RESULTS}/molecular/h2o6/crest-fair/summary.json",
        "workflow/scripts/water_v45_summary.py",
    output:
        f"{RESULTS}/molecular/h2o6/v45-n192.json",
    resources:
        mem_mb=2000,
        runtime=10,
    shell:
        "python -m workflow.scripts.water_v45_summary --summary {output}"


rule water_budget:
    input:
        "workflow/scripts/water_budget_campaign.py",
        "workflow/scripts/water_budget_summary.py",
        "workflow/scripts/water_independent_summary.py",
        "workflow/scripts/cells.py",
        f"{RESULTS}/water-env/bin/water_hexamer_fair",
    output:
        summary=f"{RESULTS}/molecular/h2o6/independent-budget.json",
        hardware=f"{RESULTS}/molecular/h2o6/independent-budget-hardware.json",
    resources:
        mem_mb=16000,
        runtime=120,
    shell:
        "python -m workflow.scripts.water_budget_campaign"
        " && python -m workflow.scripts.water_budget_summary"
        " --root {RESULTS}/molecular/h2o6/independent"
        " --summary {output.summary}"
        " --hardware {output.hardware}"


rule build_water_66:
    input:
        "workflow/lj_hit_scoring/66f64a69.patch",
        "workflow/lj_hit_scoring/water-within-budget.patch",
        "workflow/lj_hit_scoring/build_water_66.sh",
    output:
        f"{RESULTS}/water-env/bin/water_hexamer_66",
    log:
        f"{RESULTS}/logs/build/water_hexamer_66.log",
    resources:
        mem_mb=8000,
        runtime=60,
    shell:
        "bash workflow/lj_hit_scoring/build_water_66.sh {output} > {log} 2>&1"


rule water_66:
    input:
        "workflow/scripts/water_66_campaign.py",
        "workflow/scripts/water_66_summary.py",
        "workflow/scripts/water_independent_summary.py",
        "workflow/molecular/water-v10.xyz",
        binary=f"{RESULTS}/water-env/bin/water_hexamer_66",
    output:
        summary=f"{RESULTS}/molecular/h2o6/hit-scoring-66/summary.json",
        hardware=f"{RESULTS}/molecular/h2o6/hit-scoring-66/hardware.json",
    log:
        f"{RESULTS}/logs/water-66.log",
    resources:
        mem_mb=16000,
        runtime=180,
    shell:
        "python -m workflow.scripts.water_66_campaign > {log} 2>&1"
        " && python -m workflow.scripts.water_66_summary"
        " --root {RESULTS}/molecular/h2o6/hit-scoring-66"
        " --crest {RESULTS}/molecular/h2o6/independent/crest"
        " --sealed-default {RESULTS}/molecular/h2o6/independent/anneal"
        " --summary {output.summary} --hardware {output.hardware}"
        " >> {log} 2>&1"


rule water_campaign:
    input:
        water_campaign_output(),
