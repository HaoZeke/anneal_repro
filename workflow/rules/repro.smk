# Generic campaign execution. One job is one repro.yaml execution, not one seed.
# Walls that were measured with several jobs sharing one CPU set are not
# reproduced by a per-seed rule.

RESULTS = config["results_dir"]
_CAMPAIGNS = sorted({item["campaign"] for item in config["campaign_pairs"]})
_EXECUTIONS = sorted({item["execution"] for item in config["campaign_pairs"]})
CAMPAIGN_CONSTRAINT = "|".join(_CAMPAIGNS)
EXECUTION_CONSTRAINT = "|".join(_EXECUTIONS)
_BY_PAIR = {
    (item["campaign"], item["execution"]): item for item in config["campaign_pairs"]
}


rule campaign_execution:
    input:
        code="workflow/scripts/run_repro_campaign.py",
        repro=lambda wildcards: _BY_PAIR[(wildcards.campaign, wildcards.execution)][
            "path"
        ],
        handoff=lambda wildcards: _BY_PAIR[(wildcards.campaign, wildcards.execution)][
            "handoff"
        ],
    output:
        sha256=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/SHA256SUMS",
        terminal=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/TERMINAL_OK",
        hw=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/hw.json",
        archive=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/archive.sha256",
        status=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/status.json",
        summary=f"{RESULTS}/campaigns/{{campaign}}/{{execution}}/summary.json",
    log:
        f"{RESULTS}/logs/campaigns/{{campaign}}/{{execution}}.log",
    benchmark:
        f"{RESULTS}/benchmarks/campaigns/{{campaign}}/{{execution}}.jsonl"
    wildcard_constraints:
        campaign=CAMPAIGN_CONSTRAINT,
        execution=EXECUTION_CONSTRAINT,
    threads: 1
    resources:
        mem_mb=16000,
        runtime=2880,
    params:
        launch="true" if config.get("launch_searches") else "false",
        commit=config["anneal_commit"],
    run:
        shell(
            "python -m workflow.scripts.run_repro_campaign"
            " --repro {input.repro} --handoff {input.handoff}"
            " --execution {wildcards.execution}"
            " --small-dir $(dirname {output.sha256})"
            " --anneal-commit {params.commit}"
            " --launch-searches {params.launch}"
            " --mem-mb {resources.mem_mb} --runtime-min {resources.runtime}"
            " > {log} 2>&1"
        )
