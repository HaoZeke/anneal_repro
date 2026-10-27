"""The trace and entropy-temperature rules stay off the LJ75 paper cell."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_entropy_t_lj75_is_the_48_seed_grid():
    document = yaml.safe_load((ROOT / "config" / "benchmarks.yaml").read_text(encoding="utf-8"))
    lj75 = document["entropy_t"]["systems"]["lj75"]
    assert lj75["seed_count"] == 48
    assert lj75["seed_first"] == 2000
    assert lj75["budget"] == 4000000
    assert document["lj"]["systems"]["lj75"]["seed_count"] == 200
    assert document["lj_trace"]["seed"] == 2000
    assert document["lj_trace"]["budget"] == 400000
    assert document["lj_trace"]["presets"] == ["recommended", "derived"]


def test_trace_rules_are_wired_and_smoke_skips_their_figures():
    rules = (ROOT / "workflow" / "rules" / "trace.smk").read_text(encoding="utf-8")
    assert "rule lj_trace:" in rules
    assert "rule entropy_t:" in rules
    assert "rule entropy_t_diagnostic:" in rules
    common = (ROOT / "workflow" / "rules" / "common.smk").read_text(encoding="utf-8")
    assert "if config.get(\"campaign_smoke\"):" in common
    paper = (ROOT / "workflow" / "rules" / "paper.smk").read_text(encoding="utf-8")
    assert "paper_table_extra()" in paper
    assert "entropy_t_par2.svg" in paper
    patch = ROOT / "workflow" / "anneal_trace" / "trace-entropy.patch"
    assert patch.is_file()
    text = patch.read_text(encoding="utf-8")
    assert "occupancy_temperature" in text
    assert "search_trace" in text


def test_reference_comparison_ignores_the_commit_digest_and_hop_count():
    from workflow.scripts.entropy_t_diagnostic import compare_seed

    reference = {
        "n": "38",
        "seed": "2000",
        "budget": "400000",
        "reference": "-173.928427",
        "tol": "0.0001",
        "config": "recommended",
        "occupancy_temperature": "False",
        "config_digest": "abc",
        "charged": "400000",
        "best": "-173.928426590629",
        "hit": "True",
        "force_to_hit": "248",
        "hops": "6383",
    }
    rule = dict(reference)
    rule["best"] = "-173.92842659062916"
    rule["hops"] = "4715"
    rule["config_digest"] = "def"
    bugs = compare_seed(reference, rule)
    assert bugs == []
    rule["force_to_hit"] = "300"
    fields = {item[0] for item in compare_seed(reference, rule)}
    assert fields == {"force_to_hit"}
