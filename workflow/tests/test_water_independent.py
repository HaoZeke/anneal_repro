"""The independent water campaign is one anneal seed per pair."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from workflow.scripts.cells import spec_for
from workflow.scripts.water_independent_summary import (
    mcnemar_exact_p,
    newcombe_paired,
    summarize,
)


START = "faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a"
ANNEAL = "1" * 64
CREST = "2" * 64
HARDWARE = "3" * 64


def _config() -> dict:
    return {
        "repro_inputs_ready": False,
        "launch_searches": True,
        "out_root": "results/raw",
        "molecular": {
            "potential": "rgpot",
            "anneal_binary": "x",
            "crest_binary": "x",
            "paper_system": "h2o6",
            "water_campaign": "independent",
            "independent_count": 96,
            "ensemble_count": 32,
            "budget": 4000,
            "systems": {"h2o6": {"energy": -829.846965}},
        },
    }


def _spec(window: str, ensemble: str, arm: str = "anneal") -> dict:
    family = "water_crest" if arm == "crest" else "water_anneal"
    return spec_for(
        _config(),
        family,
        {"system": "h2o6", "ensemble": ensemble, "window": window, "arm": arm},
    )


def test_independent_launches_seeds_0_through_95() -> None:
    assert _spec("independent", "0")["launch_allowed"] is True
    assert _spec("independent", "95")["launch_allowed"] is True
    assert _spec("independent", "96")["launch_allowed"] is False
    assert _spec("independent", "0", "polish")["launch_allowed"] is True
    assert _spec("independent", "95", "polish")["launch_allowed"] is True
    assert _spec("window1", "31")["launch_allowed"] is True
    assert _spec("window1", "32")["launch_allowed"] is False


def test_exact_mcnemar_is_the_two_sided_binomial_tail() -> None:
    assert mcnemar_exact_p(8, 2) == 0.109375
    assert mcnemar_exact_p(5, 5) == 1.0
    assert mcnemar_exact_p(0, 0) == 1.0
    assert mcnemar_exact_p(1, 0) == 1.0


def test_newcombe_method_10_matches_the_patient_table() -> None:
    low, high = newcombe_paired(10, 5, 2, 20)
    assert low == pytest.approx(-0.06439260507117, abs=1e-14)
    assert high == pytest.approx(0.22111601789582, abs=1e-14)


def test_v7_campaign_closes_independent_cells() -> None:
    config = _config()
    config["molecular"]["water_campaign"] = "v7"
    spec = spec_for(
        config,
        "water_anneal",
        {"system": "h2o6", "ensemble": "0", "window": "independent", "arm": "anneal"},
    )
    assert spec["launch_allowed"] is False
    legacy = spec_for(
        config,
        "water_anneal",
        {"system": "h2o6", "ensemble": "0", "window": "window1", "arm": "anneal"},
    )
    assert legacy["launch_allowed"] is True


def _write_pair(
    root: Path, seed: int, anneal_hit: bool, polish_hit: bool, crest_hit: bool
) -> None:
    anneal = {
        "arm": "anneal",
        "binary_sha256": ANNEAL,
        "budget": 4000,
        "external_polish": "none",
        "hardware_sha256": HARDWARE,
        "hit": anneal_hit,
        "isomer_gate_A": "0.784112",
        "seed": seed,
        "start_sha256": START,
        "wall_seconds": f"{10 + seed / 1000:.6f}",
        "window": "independent",
    }
    polish = {
        "arm": "polish",
        "binary_sha256": ANNEAL,
        "budget": 4000,
        "external_polish": "inside",
        "hardware_sha256": HARDWARE,
        "hit": polish_hit,
        "isomer_gate_A": "0.784112",
        "seed": seed,
        "start_sha256": START,
        "wall_seconds": f"{11 + seed / 1000:.6f}",
        "window": "independent",
    }
    crest = {
        "arm": "crest",
        "binary_sha256": CREST,
        "budget": 4000,
        "classifier_sha256": ANNEAL,
        "engrad_cap_reached": True,
        "hardware_sha256": HARDWARE,
        "hit": crest_hit,
        "isomer_gate_A": "0.784112",
        "seed": seed,
        "start_sha256": START,
        "wall_seconds": f"{9 + seed / 1000:.6f}",
        "window": "independent",
    }
    for arm, row in (("anneal", anneal), ("polish", polish), ("crest", crest)):
        directory = root / arm / f"ensemble-{seed:04d}"
        directory.mkdir(parents=True)
        (directory / "status.json").write_text(json.dumps(row), encoding="utf-8")


def test_summary_uses_96_independent_pairs(tmp_path: Path) -> None:
    # CREST hits on 0-19 and 35-46. Default hits on 0-34. Polish hits on 20-69.
    for seed in range(96):
        crest_hit = seed < 20 or 35 <= seed <= 46
        _write_pair(
            tmp_path,
            seed,
            anneal_hit=seed <= 34,
            polish_hit=20 <= seed <= 69,
            crest_hit=crest_hit,
        )
    for seed, outcome in ((8, "crest+lbfgs"), (14, "lbfgs")):
        path = tmp_path / "polish" / f"ensemble-{seed:04d}" / "status.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        row["external_polish"] = outcome
        path.write_text(json.dumps(row), encoding="utf-8")
    report = summarize(tmp_path, 96)
    assert report["role"] == "paper"
    assert report["campaign"] == "independent"
    assert report["n"] == 96
    assert report["anneal_hits"] == 35
    assert report["polish_hits"] == 50
    assert report["crest_hits"] == 32
    assert report["pairing"] == "run i with run i"
    assert report["paired_wall_arm"] == "anneal"
    assert report["polish_external"] == "WATER_POLISH_EXTERNAL=1"
    assert report["polish_outcomes"] == {"inside": 94, "crest+lbfgs": 1, "lbfgs": 1}
    assert report["anneal_wilson_95"][0] < 35 / 96 < report["anneal_wilson_95"][1]
    assert report["polish_wilson_95"][0] < 50 / 96 < report["polish_wilson_95"][1]
    assert report["paired_wall_ci95_6"][0] <= float(report["paired_median_s"])
    assert float(report["paired_median_s"]) <= report["paired_wall_ci95_6"][1]
    assert report["polish_paired_wall_ci95_6"][0] <= float(report["polish_paired_median_s"])
    assert float(report["polish_paired_median_s"]) <= report["polish_paired_wall_ci95_6"][1]
    assert report["bootstrap_seed"] == 20261026
    assert report["replicates"] == 100000
    anneal = report["hit_pairs"]["anneal"]
    assert anneal["both_hit"] == 20
    assert anneal["first_arm"] == "anneal"
    assert anneal["second_arm"] == "CREST"
    assert anneal["first_arm_only"] == 15
    assert anneal["second_arm_only"] == 12
    assert anneal["neither_hit"] == 49
    assert anneal["difference"] == "anneal minus CREST"
    assert anneal["mcnemar_exact_p"] == mcnemar_exact_p(15, 12)
    low, high = newcombe_paired(20, 15, 12, 49)
    assert anneal["newcombe_95"] == [low, high]
    polish = report["hit_pairs"]["polish"]
    assert polish["both_hit"] == 12
    assert polish["first_arm"] == "polish"
    assert polish["second_arm"] == "CREST"
    assert polish["first_arm_only"] == 38
    assert polish["second_arm_only"] == 20
    assert polish["neither_hit"] == 26
    assert polish["mcnemar_exact_p"] == mcnemar_exact_p(38, 20)


def test_summary_rejects_a_polish_row_that_did_not_polish(tmp_path: Path) -> None:
    for seed in range(96):
        _write_pair(tmp_path, seed, True, True, False)
    path = tmp_path / "polish" / "ensemble-0003" / "status.json"
    row = json.loads(path.read_text(encoding="utf-8"))
    row["external_polish"] = "none"
    path.write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(SystemExit, match="external_polish"):
        summarize(tmp_path, 96)


def test_summary_rejects_a_count_other_than_96(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="96"):
        summarize(tmp_path, 32)
