rule proofs:
    output:
        f"{RESULTS}/proofs.txt",
    log:
        f"{RESULTS}/logs/proofs.log",
    benchmark:
        f"{RESULTS}/benchmarks/proofs.jsonl"
    localrule: True
    run:
        shell("""
            mkdir -p {RESULTS}
            repo=$(pwd)
            (
              cd {ANNEAL}
              PYTHONPATH=. pytest proofs/tests/ -q
              for t in thm1_bsa_visit thm2_fsa_visit thm3_metropolis thm4_log_cool; do
                PYTHONPATH=. python proofs/$t.py
              done
            ) | tee "$repo/{output}"
            """)


rule contracts:
    output:
        f"{RESULTS}/contracts.txt",
    log:
        f"{RESULTS}/logs/contracts.log",
    benchmark:
        f"{RESULTS}/benchmarks/contracts.jsonl"
    localrule: True
    run:
        shell("""
            mkdir -p {RESULTS}
            repo=$(pwd)
            (
              cd {ANNEAL}
              cargo test --test compile_contracts --test sampler_support \
                --test sweep_catches_buggy_accept --test variant_checked -- --nocapture
            ) | tee "$repo/{output}"
            """)


rule repro_tests:
    output:
        f"{RESULTS}/repro_tests.txt",
    log:
        f"{RESULTS}/logs/repro_tests.log",
    benchmark:
        f"{RESULTS}/benchmarks/repro_tests.jsonl"
    localrule: True
    run:
        shell("mkdir -p {RESULTS} && python -m pytest workflow/tests -q | tee {output}")


rule provenance:
    input:
        config="config/config.yaml",
        extras=provenance_inputs(),
    output:
        f"{RESULTS}/PROVENANCE.txt",
    log:
        f"{RESULTS}/logs/provenance.log",
    benchmark:
        f"{RESULTS}/benchmarks/provenance.jsonl"
    localrule: True
    run:
        shell(
            "python -m workflow.scripts.write_provenance --root . "
            "--config {input.config} --out {output} --extra {input.extras}"
        )


rule d1_d7_derivations:
    output:
        f"{RESULTS}/d1_d7_derivations.txt",
    log:
        f"{RESULTS}/logs/d1_d7_derivations.log",
    benchmark:
        f"{RESULTS}/benchmarks/d1_d7_derivations.jsonl"
    localrule: True
    run:
        shell("""
            mkdir -p {RESULTS}
            repo=$(pwd)
            (
              cd {ANNEAL}
              for d in d1_independence_bound d2_gle_stationarity \
                       d3_portfolio_convergence d4_thompson_allocation \
                       d5_endgame_switch d6_annealed_descent_scaling \
                       d7_budgeted_escape_window; do
                echo "=== $d ==="
                PYTHONPATH=. python proofs/$d.py
              done
            ) | tee "$repo/{output}"
            """)


rule derivations:
    output:
        f"{RESULTS}/derivations.txt",
    log:
        f"{RESULTS}/logs/derivations.log",
    benchmark:
        f"{RESULTS}/benchmarks/derivations.jsonl"
    localrule: True
    run:
        shell("""
            mkdir -p {RESULTS}
            repo=$(pwd)
            (
              cd {ANNEAL}
              for d in tensor_surrogate_derivation tensor_surrogate_theory colored_noise_sampling; do
                echo "=== $d ==="
                PYTHONPATH=. python experiments/$d.py
              done
            ) | tee "$repo/{output}"
            """)


rule tla:
    input:
        "tools/tla2tools-1.7.4.jar",
    output:
        f"{RESULTS}/tla.txt",
    log:
        f"{RESULTS}/logs/tla.log",
    benchmark:
        f"{RESULTS}/benchmarks/tla.jsonl"
    localrule: True
    run:
        shell("""
            mkdir -p {RESULTS}
            repo=$(pwd)
            (
              cd {ANNEAL}
              java -cp "$repo/tools/tla2tools-1.7.4.jar" tlc2.TLC tla/Workflow.tla \
                -config tla/small.cfg -workers auto -depth 30
            ) | tee "$repo/{output}"
            """)


rule exp1:
    output:
        f"{RESULTS}/exp1_underflow.csv",
    log:
        f"{RESULTS}/logs/exp1.log",
    benchmark:
        f"{RESULTS}/benchmarks/exp1.jsonl"
    localrule: True
    run:
        shell(
            "mkdir -p {RESULTS} && {PY} {EXP}/exp1_underflow.py --out {output} "
            "--samples {EXP_SAMPLES} --check"
        )


rule exp2:
    output:
        f"{RESULTS}/exp2_cancellation.csv",
    log:
        f"{RESULTS}/logs/exp2.log",
    benchmark:
        f"{RESULTS}/benchmarks/exp2.jsonl"
    localrule: True
    run:
        shell(
            "mkdir -p {RESULTS} && {PY} {EXP}/exp2_cancellation.py --out {output} --check"
        )


rule exp3:
    output:
        f"{RESULTS}/exp3_trajectory.csv",
    log:
        f"{RESULTS}/logs/exp3.log",
    benchmark:
        f"{RESULTS}/benchmarks/exp3.jsonl"
    localrule: True
    run:
        shell(
            "mkdir -p {RESULTS} && {PY} {EXP}/exp3_trajectory_bias.py --out {output} "
            "--seeds {EXP_SEEDS}"
        )


rule exp4:
    output:
        f"{RESULTS}/exp4_compensated.csv",
    log:
        f"{RESULTS}/logs/exp4.log",
    benchmark:
        f"{RESULTS}/benchmarks/exp4.jsonl"
    localrule: True
    run:
        shell(
            "mkdir -p {RESULTS} && {PY} {EXP}/exp4_compensated.py --out {output} "
            "--seeds {EXP_SEEDS}"
        )


rule trajectory_summary:
    input:
        f"{RESULTS}/exp4_compensated.csv",
    output:
        f"{RESULTS}/trajectory_summary.txt",
    log:
        f"{RESULTS}/logs/trajectory_summary.log",
    benchmark:
        f"{RESULTS}/benchmarks/trajectory_summary.jsonl"
    localrule: True
    run:
        shell("{PY} {EXP}/scripts/exp3_summary.py {input} {TRAJ_CHECK} | tee {output}")


rule manifest:
    input:
        manifest_inputs(),
    output:
        f"{RESULTS}/MANIFEST.txt",
    log:
        f"{RESULTS}/logs/manifest.log",
    benchmark:
        f"{RESULTS}/benchmarks/manifest.jsonl"
    localrule: True
    run:
        shell(
            "python -m workflow.scripts.write_manifest --root . --output {output} {input}"
        )
