from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "anneal"))

from workflow.scripts.write_sota_table import (  # noqa: E402
    cluster_bootstrap_draws,
    latex_table,
    paired_indicators,
)


def test_bootstrap_resamples_problems_with_all_nested_seeds():
    values = [0, 0, 1, 1]
    problems = ["p0", "p0", "p1", "p1"]
    draws = cluster_bootstrap_draws(
        values, problems, np.random.default_rng(7), samples=200
    )

    assert set(draws) <= {0.0, 50.0, 100.0}
    assert {0.0, 50.0, 100.0} <= set(draws)


def test_near_best_uses_more_wild_starting_value_reduction():
    rows = [
        {
            "problem": "p",
            "seed": "0",
            "method": "a",
            "initial": "100",
            "best": "0",
            "status": "ok",
        },
        {
            "problem": "p",
            "seed": "0",
            "method": "b",
            "initial": "100",
            "best": "0.05",
            "status": "ok",
        },
    ]

    _, near, problems = paired_indicators(rows, ["a", "b"])

    assert problems == ["p"]
    assert near == {"a": [1], "b": [1]}


def test_latex_table_escapes_methods_and_carries_protocol_label():
    rendered = latex_table(
        [
            {
                "method": "dual_annealing",
                "wins": 2,
                "win_pct": 50.0,
                "win_ci_low": 25.0,
                "win_ci_high": 75.0,
                "mean_rank": 1.5,
                "near_best_pct": 75.0,
                "near_ci_low": 50.0,
                "near_ci_high": 100.0,
                "median_work": 8000.0,
                "failures": 0,
            }
        ]
    )

    assert "dual\\_annealing" in rendered
    assert "\\label{tbl:sota}" in rendered
    assert "50.0 [25.0, 75.0]" in rendered
