# lj_trace and entropy_t build from the vendored pin plus
# workflow/anneal_trace/trace-entropy.patch. lj_board does not.


rule build_lj_trace:
    input:
        "anneal/.gitrepo",
        "anneal/Cargo.toml",
        "anneal/Cargo.lock",
        "workflow/anneal_trace/build_lj_trace.sh",
        "workflow/anneal_trace/trace-entropy.patch",
    output:
        trace=f"{RESULTS}/bin/lj_trace",
        runner=f"{RESULTS}/bin/ljrunner",
    log:
        f"{RESULTS}/logs/build/lj_trace.log",
    resources:
        mem_mb=8000,
        runtime=240,
    run:
        shell(
            "bash workflow/anneal_trace/build_lj_trace.sh {output.trace} {output.runner} > {log} 2>&1"
        )


rule lj_trace:
    input:
        code="workflow/scripts/lj_trace_run.py",
        binary=f"{RESULTS}/bin/lj_trace",
        patch="workflow/anneal_trace/trace-entropy.patch",
    output:
        sha256=f"{RESULTS}/lj-trace/{{system}}/{{preset}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/lj-trace/{{system}}/{{preset}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/lj-trace/{{system}}/{{preset}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/lj-trace/{{system}}/{{preset}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/lj-trace/{{system}}/{{preset}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/lj-trace/{{system}}/{{preset}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/lj-trace/{{system}}/{{preset}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        system=LJ_TRACE_SYSTEM_RE,
        preset=LJ_TRACE_PRESET_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=240,
    params:
        n=config["lj_trace"]["n"],
        budget=config["lj_trace"]["budget"],
        commit=config["anneal_commit"],
        configfile="config/benchmarks.yaml",
        raw=lambda wildcards: (
            f"{RESULTS}/raw/lj-trace/{wildcards.system}/{wildcards.preset}/seed-{wildcards.seed}"
        ),
        archive=lambda wildcards: (
            f"{RESULTS}/raw/lj-trace/{wildcards.system}/{wildcards.preset}/seed-{wildcards.seed}.tar.zst"
        ),
    run:
        shell(
            "python -m workflow.scripts.lj_trace_run"
            " --binary {input.binary} --n {params.n} --preset {wildcards.preset}"
            " --seed {wildcards.seed} --budget {params.budget}"
            " --small-dir $(dirname {output.sha256})"
            " --raw-dir {params.raw} --archive {params.archive}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " --anneal-commit {params.commit} --config {params.configfile}"
            " --patch {input.patch} > {log} 2>&1"
        )


rule entropy_t:
    input:
        code="workflow/scripts/entropy_t_run.py",
        binary=f"{RESULTS}/bin/ljrunner",
        patch="workflow/anneal_trace/trace-entropy.patch",
    output:
        sha256=f"{RESULTS}/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/SHA256SUMS",
        terminal=f"{RESULTS}/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/TERMINAL_OK",
        hw=f"{RESULTS}/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/hw.json",
        archive=f"{RESULTS}/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/archive.sha256",
        status=f"{RESULTS}/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}/status.json",
    log:
        f"{RESULTS}/logs/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/entropy-t/{{system}}/{{preset}}/{{arm}}/seed-{{seed}}.jsonl"
    wildcard_constraints:
        system=ENTROPY_T_SYSTEM_RE,
        preset=ENTROPY_T_PRESET_RE,
        arm=ENTROPY_T_ARM_RE,
        seed=r"\d+",
    threads: 1
    resources:
        mem_mb=8000,
        runtime=240,
    params:
        n=lambda wildcards: config["entropy_t"]["systems"][wildcards.system]["n"],
        budget=lambda wildcards: config["entropy_t"]["systems"][wildcards.system][
            "budget"
        ],
        reference=lambda wildcards: config["entropy_t"]["systems"][wildcards.system][
            "reference"
        ],
        tol=config["entropy_t"]["tolerance"],
        commit=config["anneal_commit"],
        configfile="config/benchmarks.yaml",
        raw=lambda wildcards: (
            f"{RESULTS}/raw/entropy-t/{wildcards.system}/{wildcards.preset}/{wildcards.arm}/seed-{wildcards.seed}"
        ),
        archive=lambda wildcards: (
            f"{RESULTS}/raw/entropy-t/{wildcards.system}/{wildcards.preset}/{wildcards.arm}/seed-{wildcards.seed}.tar.zst"
        ),
    run:
        shell(
            "python -m workflow.scripts.entropy_t_run"
            " --binary {input.binary} --n {params.n} --preset {wildcards.preset}"
            " --arm {wildcards.arm} --seed {wildcards.seed} --budget {params.budget}"
            " --reference={params.reference} --tol {params.tol}"
            " --small-dir $(dirname {output.sha256})"
            " --raw-dir {params.raw} --archive {params.archive}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " --anneal-commit {params.commit} --config {params.configfile}"
            " --patch {input.patch} > {log} 2>&1"
        )


rule entropy_t_diagnostic:
    input:
        code="workflow/scripts/entropy_t_diagnostic.py",
        seals=entropy_t_seal_paths(),
        reference=f"{config['entropy_t']['reference']}/summary.json",
    output:
        sha256=f"{RESULTS}/entropy-t/diagnostic/SHA256SUMS",
        terminal=f"{RESULTS}/entropy-t/diagnostic/TERMINAL_OK",
        hw=f"{RESULTS}/entropy-t/diagnostic/hw.json",
        archive=f"{RESULTS}/entropy-t/diagnostic/archive.sha256",
        status=f"{RESULTS}/entropy-t/diagnostic/status.json",
    log:
        f"{RESULTS}/logs/entropy-t/diagnostic.log",
    benchmark:
        f"{RESULTS}/benchmarks/entropy-t/diagnostic.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=60,
    params:
        commit=config["anneal_commit"],
        configfile="config/benchmarks.yaml",
    run:
        shell(
            "python -m workflow.scripts.entropy_t_diagnostic"
            " --reference-summary {input.reference} --seals {input.seals}"
            " --small-dir $(dirname {output.sha256})"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " --anneal-commit {params.commit} --config {params.configfile}"
            " > {log} 2>&1"
        )
