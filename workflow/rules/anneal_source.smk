# Public anneal develop, pinned by URL and full commit. Not the thin bundle.


rule anneal_runner:
    input:
        "workflow/scripts/fetch_anneal_source.py",
        "resources/patches/lj_cluster_search_derived.patch",
    output:
        f"{RESULTS}/anneal-source/SOURCE.txt",
    log:
        f"{RESULTS}/logs/anneal_runner.log",
    benchmark:
        f"{RESULTS}/benchmarks/anneal_runner.jsonl"
    resources:
        mem_mb=8000,
        runtime=240,
    params:
        url=config["anneal_source_url"],
        commit=config["anneal_source_commit"],
    run:
        shell(
            "python -m workflow.scripts.fetch_anneal_source"
            " --url {params.url} --commit {params.commit}"
            " --dest {RESULTS}/src/anneal"
            " --target-dir {RESULTS}/anneal-target"
            " --patch resources/patches/lj_cluster_search_derived.patch"
            " --stamp {output}"
            " > {log} 2>&1"
        )
