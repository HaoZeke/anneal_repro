# Recorded paper inputs. Complete folders are sealed after SHA256SUMS
# matches. Incomplete folders seal a fail-closed status and launch nothing.


rule entropy_t_per_seed:
    input:
        "workflow/scripts/seal_recorded_input.py",
        "resources/anneal-repro-inputs/SHA256SUMS",
    output:
        sha256=f"{RESULTS}/inputs/entropy-t/SHA256SUMS",
        terminal=f"{RESULTS}/inputs/entropy-t/TERMINAL_OK",
        hw=f"{RESULTS}/inputs/entropy-t/hw.json",
        archive=f"{RESULTS}/inputs/entropy-t/archive.sha256",
        status=f"{RESULTS}/inputs/entropy-t/status.json",
    log:
        f"{RESULTS}/logs/inputs/entropy-t.log",
    benchmark:
        f"{RESULTS}/benchmarks/inputs/entropy-t.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=30,
    params:
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.seal_recorded_input entropy"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit} --config config/benchmarks.yaml"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )


rule reference_minima:
    input:
        "workflow/scripts/seal_recorded_input.py",
        "resources/anneal-repro-inputs/SHA256SUMS",
    output:
        sha256=f"{RESULTS}/inputs/reference-minima/SHA256SUMS",
        terminal=f"{RESULTS}/inputs/reference-minima/TERMINAL_OK",
        hw=f"{RESULTS}/inputs/reference-minima/hw.json",
        archive=f"{RESULTS}/inputs/reference-minima/archive.sha256",
        status=f"{RESULTS}/inputs/reference-minima/status.json",
    log:
        f"{RESULTS}/logs/inputs/reference-minima.log",
    benchmark:
        f"{RESULTS}/benchmarks/inputs/reference-minima.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=30,
    params:
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.seal_recorded_input reference"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit} --config config/benchmarks.yaml"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )


rule lj150_budget:
    input:
        "workflow/scripts/seal_recorded_input.py",
        "resources/anneal-repro-inputs/SHA256SUMS",
    output:
        sha256=f"{RESULTS}/inputs/lj150-budget/SHA256SUMS",
        terminal=f"{RESULTS}/inputs/lj150-budget/TERMINAL_OK",
        hw=f"{RESULTS}/inputs/lj150-budget/hw.json",
        archive=f"{RESULTS}/inputs/lj150-budget/archive.sha256",
        status=f"{RESULTS}/inputs/lj150-budget/status.json",
    log:
        f"{RESULTS}/logs/inputs/lj150-budget.log",
    benchmark:
        f"{RESULTS}/benchmarks/inputs/lj150-budget.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=30,
    params:
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.seal_recorded_input lj150"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit} --config config/benchmarks.yaml"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )


rule gofee_equal_wall_cost_shares:
    input:
        "workflow/scripts/seal_recorded_input.py",
        "resources/anneal-repro-inputs/SHA256SUMS",
    output:
        sha256=f"{RESULTS}/inputs/gofee-equal-wall/SHA256SUMS",
        terminal=f"{RESULTS}/inputs/gofee-equal-wall/TERMINAL_OK",
        hw=f"{RESULTS}/inputs/gofee-equal-wall/hw.json",
        archive=f"{RESULTS}/inputs/gofee-equal-wall/archive.sha256",
        status=f"{RESULTS}/inputs/gofee-equal-wall/status.json",
    log:
        f"{RESULTS}/logs/inputs/gofee-equal-wall.log",
    benchmark:
        f"{RESULTS}/benchmarks/inputs/gofee-equal-wall.jsonl"
    localrule: True
    resources:
        mem_mb=2000,
        runtime=30,
    params:
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.seal_recorded_input gofee"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit} --config config/benchmarks.yaml"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )


rule lj_occupancy_calibration:
    input:
        script="workflow/scripts/lj_occupancy_calibration.py",
        binary="resources/anneal-repro-inputs/lj38-occupancy-calibration/binaries/lj_census_calibration",
        libira="resources/anneal-repro-inputs/lj38-occupancy-calibration/libira.so",
    output:
        signature=f"{RESULTS}/calibration/lj38.json",
        pairs=f"{RESULTS}/calibration/lj38.jsonl",
        sha256=f"{RESULTS}/calibration/lj38-seal/SHA256SUMS",
        terminal=f"{RESULTS}/calibration/lj38-seal/TERMINAL_OK",
        hw=f"{RESULTS}/calibration/lj38-seal/hw.json",
        archive=f"{RESULTS}/calibration/lj38-seal/archive.sha256",
        status=f"{RESULTS}/calibration/lj38-seal/status.json",
    log:
        f"{RESULTS}/logs/calibration/lj38.log",
    benchmark:
        f"{RESULTS}/benchmarks/calibration/lj38.jsonl"
    localrule: True
    resources:
        mem_mb=4000,
        runtime=60,
    params:
        commit=config["anneal_commit"],
        configfile="config/benchmarks.yaml",
    run:
        shell(
            "python -m workflow.scripts.lj_occupancy_calibration"
            " --binary {input.binary} --libira {input.libira}"
            " --signature {output.signature} --pairs {output.pairs}"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit} --config {params.configfile}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )
