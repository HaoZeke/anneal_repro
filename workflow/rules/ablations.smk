rule entropy_cell:
    input:
        "workflow/scripts/cells.py",
    output:
        sha256=f"{RESULTS}/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/entropy/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        system=ENTROPY_SYSTEM_RE,
        preset=LJ_PRESET_RE,
        arm=ENTROPY_ARM_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=1440,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family entropy"
            " --system {wildcards.system} --preset {wildcards.preset}"
            " --arm {wildcards.arm} --seed {wildcards.seed}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )


rule ablation:
    input:
        code="workflow/scripts/cells.py",
        calibration=lambda wildcards: ancient(
            config["ablations"]["calibration"][wildcards.system]
        ),
    output:
        sha256=f"{RESULTS}/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}/SHA256SUMS",
        terminal=f"{RESULTS}/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}/TERMINAL_OK",
        hw=f"{RESULTS}/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}/hw.json",
        archive=f"{RESULTS}/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}/archive.sha256",
        status=f"{RESULTS}/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}/status.json",
    log:
        f"{RESULTS}/logs/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/ablation/{{mechanism}}/{{system}}/{{arm}}/index-{{index}}.jsonl"
    wildcard_constraints:
        mechanism=ABLATION_MECHANISM_RE,
        system=ABLATION_SYSTEM_RE,
        arm=ABLATION_ARM_RE,
        index=r"\d{4}",
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family ablation"
            " --mechanism {wildcards.mechanism} --system {wildcards.system}"
            " --arm {wildcards.arm} --index {wildcards.index}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )


rule gofee_cell:
    input:
        code="workflow/scripts/cells.py",
        wall_cap=f"{RESULTS}/gofee/summary/status.json",
    output:
        sha256=f"{RESULTS}/gofee/{{system}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/gofee/{{system}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/gofee/{{system}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/gofee/{{system}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/gofee/{{system}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/gofee/{{system}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/gofee/{{system}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        system=GOFEE_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=1440,
    params:
        configs=CONFIG_ARGS,
    run:
        shell(
            "python -m workflow.scripts.cells --family gofee"
            " --system {wildcards.system} --seed {wildcards.seed}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " {params.configs} > {log} 2>&1"
        )
