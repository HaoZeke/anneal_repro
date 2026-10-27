"""The budget check keeps the polish inside 4000 calls."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from workflow.scripts.water_budget_summary import summarize
from workflow.scripts.water_independent_summary import (
    GATE,
    START,
    mcnemar_exact_p,
    newcombe_paired,
)


def _write(root: Path, arm: str, seed: int, **fields: object) -> None:
    row = {
        "arm": arm,
        "budget": 4000,
        "hit": True,
        "isomer_gate_A": GATE,
        "seed": seed,
        "start_sha256": START,
        "window": "independent",
    }
    row.update(fields)
    path = root / arm / f"ensemble-{seed:04d}" / "status.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")


def _campaign(root: Path) -> None:
    for seed in range(96):
        inside = seed != 8
        recorded_hit = seed % 2 == 0
        _write(
            root,
            "polish",
            seed,
            external_polish="inside" if inside else "crest+lbfgs",
            force_count=4000 if inside else 4137,
            hit=recorded_hit,
        )
        _write(root, "crest", seed, hit=seed < 40)
        fair = {
            "fair_source": "recorded-inside" if inside else "rerun",
            "force_count": 4000,
            "hardware_sha256": "ab",
            "hit": recorded_hit,
            "polish_calls": 0 if inside else 139,
            "polish_crest_calls": 0,
            "polish_lbfgs_calls": 0 if inside else 136,
            "polish_reeval_calls": 0 if inside else 1,
            "search_calls": 4000 if inside else 3861,
            "total_calls": 4000,
        }
        if not inside:
            fair.update(
                probe_external_polish="crest+lbfgs",
                probe_force_calls=4137,
                probe_polish_calls=139,
                probe_polish_crest_calls=2,
                probe_polish_lbfgs_calls=136,
                probe_polish_reeval_calls=1,
                probe_search_calls=4000,
            )
        _write(root, "polish-fair", seed, **fair)
        _write(
            root,
            "crest-polished",
            seed,
            hit=seed < 50,
            md_calls=4000,
            polish_calls=10,
            polish_crest_calls=5,
            polish_lbfgs_calls=4,
            polish_only=1,
            polish_reeval_calls=1,
            search_calls=0,
            total_calls=4010,
        )


def test_budget_summary_charges_the_replay_and_keeps_the_fair_total(tmp_path: Path) -> None:
    _campaign(tmp_path)
    report = summarize(tmp_path)
    calls = report["recorded_polish_calls"]
    assert calls["seeds_over_budget"] == 1
    seed8 = calls["rows"][8]
    assert seed8["search_calls"] == 4000
    assert seed8["polish_lbfgs_calls"] == 136
    assert seed8["polish_crest_calls"] == 2
    assert seed8["polish_reeval_calls"] == 1
    assert seed8["total_calls"] == 4139
    assert seed8["over_budget"] is True
    assert calls["rows"][0]["total_calls"] == 4000
    assert report["charged_polish"]["max_total_calls"] == 4000
    assert report["fair"]["hits"] == 48
    assert report["crest_hits"] == 40
    contrast = report["fair"]["contrast"]
    assert contrast["both_hit"] == 20
    assert contrast["only_anneal_hit"] == 28
    assert contrast["only_crest_hit"] == 20
    assert contrast["neither_hit"] == 28
    assert contrast["mcnemar_exact_p"] == mcnemar_exact_p(28, 20)
    assert contrast["newcombe_95"] == pytest.approx(
        newcombe_paired(20, 28, 20, 28), abs=1e-12
    )
    paired = report["paired_with_crest_post_step"]["contrast"]
    assert report["recorded_polish_hits"] == 48
    assert report["crest_polished"]["hits"] == 50
    assert paired["only_anneal_hit"] == 23
    assert paired["only_crest_hit"] == 25
    assert paired["mcnemar_exact_p"] == mcnemar_exact_p(23, 25)


def test_a_fair_total_over_4000_is_rejected(tmp_path: Path) -> None:
    _campaign(tmp_path)
    path = tmp_path / "polish-fair" / "ensemble-0000" / "status.json"
    row = json.loads(path.read_text(encoding="utf-8"))
    row["force_count"] = 4001
    row["search_calls"] = 4001
    row["total_calls"] = 4001
    path.write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(SystemExit, match="exceeds"):
        summarize(tmp_path)
