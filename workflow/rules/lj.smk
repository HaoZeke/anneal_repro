# LJ cells stay generic: systems, presets, and seed counts come from config.
# lj_board is built from the anneal/.gitrepo pin.


rule build_lj_board:
    input:
        "anneal/.gitrepo",
        "anneal/Cargo.toml",
        "anneal/Cargo.lock",
        "workflow/lj_csm/lj_board.rs",
        "workflow/lj_csm/build_lj_board.sh",
    output:
        f"{RESULTS}/bin/lj_board",
    log:
        f"{RESULTS}/logs/build/lj_board.log",
    resources:
        mem_mb=8000,
        runtime=240,
    run:
        shell("bash workflow/lj_csm/build_lj_board.sh {output} > {log} 2>&1")


rule lj_cell:
    input:
        code="workflow/scripts/cells.py",
        binary=f"{RESULTS}/bin/lj_board",
    output:
        sha256=f"{RESULTS}/lj/{{system}}/{{preset}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/lj/{{system}}/{{preset}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/lj/{{system}}/{{preset}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/lj/{{system}}/{{preset}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/lj/{{system}}/{{preset}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/lj/{{system}}/{{preset}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/lj/{{system}}/{{preset}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        system=LJ_SYSTEM_RE,
        preset=LJ_PRESET_RE,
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
            "python -m workflow.scripts.cells --family lj"
            " --system {wildcards.system} --preset {wildcards.preset} --seed {wildcards.seed}"
            " --binary {input.binary}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} {params.launch} > {log} 2>&1"
        )


rule lj_ensemble:
    input:
        code="workflow/scripts/cells.py",
        calibration=lambda wildcards: ancient(
            config["ensemble"]["calibration"][wildcards.system]
        ),
    output:
        sha256=f"{RESULTS}/ensemble/{{system}}/{{arm}}/index-{{index}}/SHA256SUMS",
        terminal=f"{RESULTS}/ensemble/{{system}}/{{arm}}/index-{{index}}/TERMINAL_OK",
        hw=f"{RESULTS}/ensemble/{{system}}/{{arm}}/index-{{index}}/hw.json",
        archive=f"{RESULTS}/ensemble/{{system}}/{{arm}}/index-{{index}}/archive.sha256",
        status=f"{RESULTS}/ensemble/{{system}}/{{arm}}/index-{{index}}/status.json",
    log:
        f"{RESULTS}/logs/ensemble/{{system}}/{{arm}}/index-{{index}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/ensemble/{{system}}/{{arm}}/index-{{index}}.jsonl"
    wildcard_constraints:
        system=ENSEMBLE_SYSTEM_RE,
        arm=ENSEMBLE_ARM_RE,
        index=r"\d{4}",
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family ensemble"
            " --system {wildcards.system} --arm {wildcards.arm} --index {wildcards.index}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )


rule occupancy_ensemble:
    input:
        code="workflow/scripts/cells.py",
        calibration=lambda wildcards: ancient(
            config["occupancy"]["calibration"][wildcards.system]
        ),
    output:
        sha256=f"{RESULTS}/occupancy/{{system}}/index-{{index}}/SHA256SUMS",
        terminal=f"{RESULTS}/occupancy/{{system}}/index-{{index}}/TERMINAL_OK",
        hw=f"{RESULTS}/occupancy/{{system}}/index-{{index}}/hw.json",
        archive=f"{RESULTS}/occupancy/{{system}}/index-{{index}}/archive.sha256",
        status=f"{RESULTS}/occupancy/{{system}}/index-{{index}}/status.json",
    log:
        f"{RESULTS}/logs/occupancy/{{system}}/index-{{index}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/occupancy/{{system}}/index-{{index}}.jsonl"
    wildcard_constraints:
        system=OCCUPANCY_RE,
        index=r"\d{4}",
    threads: 1
    resources:
        # mem_mb 0 suppresses --mem. Do not replace it with a positive default.
        mem_mb=0,
        nodes=1,
        tasks=48,
        cpus_per_task=1,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family occupancy"
            " --system {wildcards.system} --index {wildcards.index}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb 0 --runtime-min 5760"
            " {params.configs} > {log} 2>&1"
        )
