"""Hit-scoring log parse, PAR-2, and the vendored reference medians."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

from workflow.scripts.lj_hit_scoring_summary import (
    GMIN_CALL_PAR2,
    block_stats,
    differing_seeds,
    gmin_ratio,
    parse_control_log,
)
from workflow.scripts.water_66_campaign import parse_seed, polish_reserve

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "resources" / "anneal-hit-scoring-v1" / "lj"


def test_reference_blocks_match_the_reported_medians():
    expected = {
        "lj38-recommended.txt": (72, 72, 1814.5),
        "lj38-derived.txt": (72, 72, 1886.0),
        "lj75-recommended.txt": (48, 38, 1214956.5),
        "lj75-derived.txt": (48, 43, 1631324),
    }
    budgets = {
        "lj38-recommended.txt": 400_000,
        "lj38-derived.txt": 400_000,
        "lj75-recommended.txt": 4_000_000,
        "lj75-derived.txt": 4_000_000,
    }
    for name, (n, hits, median) in expected.items():
        _header, rows = parse_control_log((REFERENCE / name).read_text(encoding="utf-8"))
        stats = block_stats(rows, budgets[name])
        assert stats["n"] == n
        assert stats["hits"] == hits
        assert stats["median_force_to_hit"] == median


def test_a_miss_is_twice_the_budget_and_the_old_headline_is_under_half():
    rows = [
        {"hit": True, "force_to_hit": 10, "seed": 1},
        {"hit": False, "force_to_hit": None, "seed": 2},
    ]
    stats = block_stats(rows, 100)
    assert stats["par2_exact"] == str(Fraction(10 + 200, 2))
    # 27107.045 is the 200-seed lj_cell number, not this campaign.
    ratio = gmin_ratio("27107.045")
    assert ratio is not None
    assert ratio["under_half_of_optbench"]
    assert Fraction("27107.045") * 2 < Fraction(GMIN_CALL_PAR2)


def test_seed_diff_is_the_printed_best_and_the_hit():
    ours = [{"seed": 1, "best": "-1.000000", "force_count": 4, "force_to_hit": 2, "hit": True}]
    reference = [{"seed": 1, "best": "-1.000000", "force_count": 4, "force_to_hit": None, "hit": False}]
    diffs = differing_seeds(ours, reference)
    assert diffs[0]["seed"] == 1
    assert {item["field"] for item in diffs[0]["fields"]} == {"force_to_hit", "hit"}


def test_water_reserve_adds_the_uncharged_crest_calls():
    text = "\n".join(
        [
            "budget: 4000",
            "seed: 3",
            "phase_lbfgs_calls: 20",
            "external_polish_calls: 2",
            "phase_crest_check_calls: 1",
            "phase_lbfgs2_calls: 5",
            "isomer_gate_A: 0.784112",
        ]
    )
    parsed = parse_seed(text, 3)
    assert polish_reserve(parsed) == 28
    assert parsed["budget"] == "4000"
