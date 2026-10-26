from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_cutest_shard_caches_follow_configured_results_directory():
    snakefile = (ROOT / "workflow" / "rules" / "cutest.smk").read_text(encoding="utf-8")

    assert 'f"{RESULTS}/shards/.cache-{w.i}"' in snakefile
    assert 'f"{RESULTS}/sota-shards/.cache-{w.i}"' in snakefile
    assert 'f"results/shards/.cache-{w.i}"' not in snakefile
    assert 'f"results/sota-shards/.cache-{w.i}"' not in snakefile
