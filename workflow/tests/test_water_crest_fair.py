"""The fair CREST reserve is the uncharged polish maximum, and totals stay capped."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from workflow.scripts.water_crest_fair import COUNT, _assert_rows, measure_reserve


def _probe(root: Path, seed: int, polish: int) -> None:
    dest = root / f"ensemble-{seed:04d}"
    dest.mkdir(parents=True)
    row = {
        "arm": "crest-polished",
        "md_calls": 4000,
        "polish_calls": polish,
        "seed": seed,
        "total_calls": 4000 + polish,
        "within_budget": 0,
    }
    (dest / "status.json").write_text(json.dumps(row), encoding="utf-8")


def test_reserve_is_the_maximum_uncharged_polish(tmp_path: Path) -> None:
    for seed, polish in ((0, 10), (1, 618), (2, 0)):
        _probe(tmp_path, seed, polish)
    # The campaign measures seeds 0-95. Fill the rest with zeros.
    for seed in range(3, 96):
        _probe(tmp_path, seed, 0)
    found = measure_reserve(tmp_path)
    assert found["reserve"] == 618
    assert found["seed"] == 1
    assert found["crest_engrad_cap"] == 3382


def test_a_row_above_4000_is_rejected() -> None:
    rows = []
    for seed in range(COUNT):
        rows.append(
            {
                "seed": seed,
                "crest_engrad_cap": 3382,
                "polish_reserve": 618,
                "crest_calls": 3382,
                "polish_calls": 0,
                "total_calls": 3382,
                "isomer_gate_A": "0.784112",
            }
        )
    rows[3]["polish_calls"] = 619
    rows[3]["total_calls"] = 4001
    with pytest.raises(SystemExit):
        _assert_rows(rows, 618, 3382)
