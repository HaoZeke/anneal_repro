from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "anneal"))

from workflow.scripts.write_sota_table import cluster_bootstrap_draws  # noqa: E402


def test_bootstrap_resamples_problems_with_all_nested_seeds():
    values = [0, 0, 1, 1]
    problems = ["p0", "p0", "p1", "p1"]
    draws = cluster_bootstrap_draws(
        values, problems, np.random.default_rng(7), samples=200
    )

    assert set(draws) <= {0.0, 50.0, 100.0}
    assert {0.0, 50.0, 100.0} <= set(draws)
