rule family_status:
    input:
        "workflow/scripts/paper_products.py",
    output:
        sha256=f"{RESULTS}/status/SHA256SUMS",
        terminal=f"{RESULTS}/status/TERMINAL_OK",
        hw=f"{RESULTS}/status/hw.json",
        archive=f"{RESULTS}/status/archive.sha256",
        status=f"{RESULTS}/status/status.json",
        families=f"{RESULTS}/status/families.json",
    log:
        f"{RESULTS}/logs/family_status.log",
    benchmark:
        f"{RESULTS}/benchmarks/family_status.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=60,
    params:
        configs=CONFIG_ARGS,
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.paper_products"
            " --anneal-commit {params.commit} {params.configs}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " family --small-dir $(dirname {output.sha256})"
            " > {log} 2>&1"
        )


rule gofee_summary:
    input:
        code="workflow/scripts/paper_products.py",
        competitors=config["gofee"]["competitors_csv"],
    output:
        sha256=f"{RESULTS}/gofee/summary/SHA256SUMS",
        terminal=f"{RESULTS}/gofee/summary/TERMINAL_OK",
        hw=f"{RESULTS}/gofee/summary/hw.json",
        archive=f"{RESULTS}/gofee/summary/archive.sha256",
        status=f"{RESULTS}/gofee/summary/status.json",
        competitors_json=f"{RESULTS}/gofee/summary/competitors.json",
    log:
        f"{RESULTS}/logs/gofee_summary.log",
    benchmark:
        f"{RESULTS}/benchmarks/gofee_summary.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=60,
    params:
        configs=CONFIG_ARGS,
        commit=config["anneal_commit"],
        budget=config["gofee"]["budget"],
    run:
        shell(
            "python -m workflow.scripts.paper_products"
            " --anneal-commit {params.commit} {params.configs}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " gofee --competitors {input.competitors}"
            " --small-dir $(dirname {output.sha256}) --budget {params.budget}"
            " > {log} 2>&1"
        )


rule entropy_summary:
    input:
        code="workflow/scripts/paper_products.py",
        summary="resources/entropy/summary.json",
        per_seed=f"{RESULTS}/campaigns/entropy-T-v2/per_seed/status.json",
    output:
        sha256=f"{RESULTS}/entropy/summary/SHA256SUMS",
        terminal=f"{RESULTS}/entropy/summary/TERMINAL_OK",
        hw=f"{RESULTS}/entropy/summary/hw.json",
        archive=f"{RESULTS}/entropy/summary/archive.sha256",
        status=f"{RESULTS}/entropy/summary/status.json",
        summary_json=f"{RESULTS}/entropy/summary/summary.json",
    log:
        f"{RESULTS}/logs/entropy_summary.log",
    benchmark:
        f"{RESULTS}/benchmarks/entropy_summary.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=60,
    params:
        configs=CONFIG_ARGS,
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.paper_products"
            " --anneal-commit {params.commit} {params.configs}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " entropy --summary {input.summary}"
            " --per-seed-status {input.per_seed}"
            " --small-dir $(dirname {output.sha256})"
            " > {log} 2>&1"
        )


rule paper_tables:
    input:
        code="workflow/scripts/paper_products.py",
        family_status=f"{RESULTS}/status/status.json",
        families_json=f"{RESULTS}/status/families.json",
        gofee_status=f"{RESULTS}/gofee/summary/status.json",
        entropy_status=f"{RESULTS}/entropy/summary/status.json",
        entropy_summary=f"{RESULTS}/entropy/summary/summary.json",
        water_status=f"{RESULTS}/campaigns/water-v7/water_v7_bootstrap/status.json",
        lj_board=config["lj"]["produced_board"],
        entropy_input_status=f"{RESULTS}/inputs/entropy-t/status.json",
        reference_input_status=f"{RESULTS}/inputs/reference-minima/status.json",
        lj150_input_status=f"{RESULTS}/inputs/lj150-budget/status.json",
        gofee_input_status=f"{RESULTS}/inputs/gofee-equal-wall/status.json",
        calibration_status=f"{RESULTS}/calibration/lj38-seal/status.json",
        live=paper_table_extra(),
    output:
        families_csv=f"{RESULTS}/paper/families.csv",
        families_tex=f"{RESULTS}/paper/families.tex",
        water_csv=f"{RESULTS}/paper/water.csv",
        water_tex=f"{RESULTS}/paper/water.tex",
        gofee_csv=f"{RESULTS}/paper/gofee.csv",
        gofee_tex=f"{RESULTS}/paper/gofee.tex",
        entropy_csv=f"{RESULTS}/paper/entropy.csv",
        entropy_tex=f"{RESULTS}/paper/entropy.tex",
        water_svg=f"{RESULTS}/paper/water_gap.svg",
        entropy_svg=f"{RESULTS}/paper/entropy_par2.svg",
        lj_csv=f"{RESULTS}/paper/lj.csv",
        lj_tex=f"{RESULTS}/paper/lj.tex",
        inputs_csv=f"{RESULTS}/paper/inputs.csv",
        inputs_tex=f"{RESULTS}/paper/inputs.tex",
        lj_trace_csv=f"{RESULTS}/paper/lj_trace.csv",
        lj_trace_tex=f"{RESULTS}/paper/lj_trace.tex",
        entropy_t_csv=f"{RESULTS}/paper/entropy_t.csv",
        entropy_t_tex=f"{RESULTS}/paper/entropy_t.tex",
        entropy_t_svg=f"{RESULTS}/paper/entropy_t_par2.svg",
        manifest=f"{RESULTS}/paper/MANIFEST.txt",
        sha256=f"{RESULTS}/paper/SHA256SUMS",
        terminal=f"{RESULTS}/paper/TERMINAL_OK",
        hw=f"{RESULTS}/paper/hw.json",
        archive=f"{RESULTS}/paper/archive.sha256",
        status=f"{RESULTS}/paper/status.json",
    log:
        f"{RESULTS}/logs/paper_tables.log",
    benchmark:
        f"{RESULTS}/benchmarks/paper_tables.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=60,
    params:
        configs=CONFIG_ARGS,
        commit=config["anneal_commit"],
        live=paper_live_flags(),
    run:
        shell(
            "python -m workflow.scripts.paper_products"
            " --anneal-commit {params.commit} {params.configs}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " tables"
            " --family-status {input.family_status}"
            " --families-json {input.families_json}"
            " --gofee-status {input.gofee_status}"
            " --entropy-status {input.entropy_status}"
            " --entropy-summary {input.entropy_summary}"
            " --water-status {input.water_status}"
            " --lj-board {input.lj_board}"
            " --entropy-input-status {input.entropy_input_status}"
            " --reference-input-status {input.reference_input_status}"
            " --lj150-input-status {input.lj150_input_status}"
            " --gofee-input-status {input.gofee_input_status}"
            " --calibration-status {input.calibration_status}"
            " {params.live}"
            " --out-dir $(dirname {output.sha256})"
            " > {log} 2>&1"
        )
