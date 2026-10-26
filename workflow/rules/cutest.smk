rule cutest_shard:
    output:
        f"{RESULTS}/shards/cutest_shard_{{i}}.csv",
    log:
        f"{RESULTS}/logs/shards/cutest_shard_{{i}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/shards/cutest_shard_{{i}}.jsonl"
    threads: 1
    resources:
        mem_mb=4000,
        runtime=300,
    params:
        cache=lambda w: f"{RESULTS}/shards/.cache-{w.i}",
        maxp=_maybe("--max-problems", MAX_PROBLEMS),
        maxt=(
            f"--max-timeouts-per-target {MAX_TIMEOUTS_PER_TARGET}"
            if MAX_TIMEOUTS_PER_TARGET > 0
            else ""
        ),
        surrogate=(
            f"--reduce --surrogate-dim-threshold {SURROGATE_DIM} "
            f"--surrogate-k {SURROGATE_K} --surrogate-degree {SURROGATE_DEGREE}"
            if SURROGATE_DIM > 0
            else ""
        ),
    run:
        shell("""
            mkdir -p {RESULTS}/shards {params.cache}
            repo=$(pwd)
            (
              cd {ANNEAL}
              PYTHONPATH="$repo/{ANNEAL}" python experiments/scripts/run_cutest_full_suite.py \
                --out "$repo/{output}" --seeds {SEEDS} --dim-cap {DIM_CAP} \
                --pycutest-cache "$repo/{params.cache}" \
                --per-problem-timeout {PER_PROBLEM_TIMEOUT} --n-epochs {N_EPOCHS} \
                --k-fixed {K_FIXED} --shard-count {SHARDS} --shard-index {wildcards.i} \
                --evict-cache {params.maxp} {params.maxt} {params.surrogate}
            )
            """)


rule cutest_combine:
    input:
        expand(f"{RESULTS}/shards/cutest_shard_{{i}}.csv", i=range(SHARDS)),
    output:
        f"{RESULTS}/cutest_full.csv",
    log:
        f"{RESULTS}/logs/cutest_combine.log",
    benchmark:
        f"{RESULTS}/benchmarks/cutest_combine.jsonl"
    localrule: True
    run:
        shell(
            "PYTHONPATH={ANNEAL} python {EXP}/scripts/combine_cutest_shards.py "
            "{input} --out {output}"
        )


rule cutest_summary:
    input:
        csv=f"{RESULTS}/cutest_full.csv",
    output:
        summary=f"{RESULTS}/cutest_summary.csv",
    log:
        f"{RESULTS}/logs/cutest_summary.log",
    benchmark:
        f"{RESULTS}/benchmarks/cutest_summary.jsonl"
    localrule: True
    run:
        shell("""
            repo=$(pwd)
            (
              cd {ANNEAL}
              PYTHONPATH="$repo/{ANNEAL}" python experiments/scripts/summarize_cutest_benchmarks.py \
                "$repo/{input.csv}" --out "$repo/{output.summary}"
            )
            """)


rule cutest_figures:
    input:
        csv=f"{RESULTS}/cutest_full.csv",
    output:
        performance=f"{FIG}/cutest_performance_profile.png",
        data=f"{FIG}/cutest_data_profile.png",
        pareto=f"{FIG}/cutest_pareto.png",
    log:
        f"{RESULTS}/logs/cutest_figures.log",
    benchmark:
        f"{RESULTS}/benchmarks/cutest_figures.jsonl"
    localrule: True
    params:
        scratch=f"{FIG}/.cutest-render",
    run:
        shell("""
            mkdir -p {params.scratch}
            repo=$(pwd)
            (
              cd {ANNEAL}
              PYTHONPATH="$repo/{ANNEAL}" python experiments/scripts/render_plots.py \
                "$repo/{input.csv}" "$repo/{params.scratch}" --drivers {FIGURE_DRIVERS}
            )
            cp {params.scratch}/performance_profile.png {output.performance}
            cp {params.scratch}/data_profile.png {output.data}
            cp {params.scratch}/pareto.png {output.pareto}
            """)


rule vendor_pin:
    input:
        f"{ANNEAL}/.gitrepo",
    output:
        f"{RESULTS}/vendor.pin",
    log:
        f"{RESULTS}/logs/vendor_pin.log",
    benchmark:
        f"{RESULTS}/benchmarks/vendor_pin.jsonl"
    localrule: True
    run:
        shell("python -m workflow.scripts.vendor_pin {input} {output}")


rule sota_shard:
    input:
        f"{RESULTS}/vendor.pin",
    output:
        f"{RESULTS}/sota-shards/sota_shard_{{i}}.csv",
    log:
        f"{RESULTS}/logs/sota-shards/sota_shard_{{i}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/sota-shards/sota_shard_{{i}}.jsonl"
    threads: 1
    resources:
        mem_mb=5000,
        runtime=720,
    params:
        cache=lambda w: f"{RESULTS}/sota-shards/.cache-{w.i}",
    run:
        shell("""
            mkdir -p {RESULTS}/sota-shards {params.cache}
            repo=$(pwd)
            (
              cd {ANNEAL}
              PYTHONPATH="$repo/{ANNEAL}" python experiments/scripts/sota_cutest.py \
                --out "$repo/{output}" --seeds {SOTA_SEEDS} --dim-cap {SOTA_DIM_CAP} \
                --max-problems {SOTA_MAX_PROBLEMS} --budget {SOTA_BUDGET} \
                --bench-root "$repo/{ANNEAL}" --pycutest-cache "$repo/{params.cache}" \
                --problem-manifest "$repo/{SOTA_MANIFEST}" --methods {SOTA_METHODS} \
                --shard-count {SOTA_SHARDS} --shard-index {wildcards.i}
            )
            """)


rule sota_combine:
    input:
        expand(f"{RESULTS}/sota-shards/sota_shard_{{i}}.csv", i=range(SOTA_SHARDS)),
    output:
        f"{RESULTS}/sota_full.csv",
    log:
        f"{RESULTS}/logs/sota_combine.log",
    benchmark:
        f"{RESULTS}/benchmarks/sota_combine.jsonl"
    localrule: True
    run:
        shell(
            "PYTHONPATH={ANNEAL} python workflow/scripts/combine_sota_shards.py {input} "
            "--out {output} --manifest {SOTA_MANIFEST} --methods {SOTA_METHODS} "
            "--seeds {SOTA_SEEDS} --max-problems {SOTA_MAX_PROBLEMS}"
        )


rule sota_summary:
    input:
        f"{RESULTS}/sota_full.csv",
    output:
        f"{RESULTS}/sota_summary.txt",
    log:
        f"{RESULTS}/logs/sota_summary.log",
    benchmark:
        f"{RESULTS}/benchmarks/sota_summary.jsonl"
    localrule: True
    run:
        shell(
            "PYTHONPATH={ANNEAL} python {ANNEAL}/experiments/scripts/summarize_sota.py "
            "{input} | tee {output}"
        )


rule sota_table:
    input:
        f"{RESULTS}/sota_full.csv",
    output:
        csv=f"{RESULTS}/sota_table.csv",
        org=f"{RESULTS}/sota_table.org",
        tex=f"{RESULTS}/sota_table.tex",
    log:
        f"{RESULTS}/logs/sota_table.log",
    benchmark:
        f"{RESULTS}/benchmarks/sota_table.jsonl"
    localrule: True
    run:
        shell(
            "PYTHONPATH={ANNEAL} python workflow/scripts/write_sota_table.py {input} "
            "--out-csv {output.csv} --out-org {output.org} --out-tex {output.tex}"
        )
