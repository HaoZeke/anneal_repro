"""The independent water campaign is one anneal seed per pair."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from workflow.scripts.cells import spec_for
from workflow.scripts.water_independent_summary import summarize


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
    assert _spec("window1", "31")["launch_allowed"] is True
    assert _spec("window1", "32")["launch_allowed"] is False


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


def _write_pair(root: Path, seed: int, anneal_hit: bool, crest_hit: bool) -> None:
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
    for arm, row in (("anneal", anneal), ("crest", crest)):
        directory = root / arm / f"ensemble-{seed:04d}"
        directory.mkdir(parents=True)
        (directory / "status.json").write_text(json.dumps(row), encoding="utf-8")


def test_summary_uses_96_independent_pairs(tmp_path: Path) -> None:
    for seed in range(96):
        _write_pair(tmp_path, seed, anneal_hit=seed < 40, crest_hit=seed < 30)
    report = summarize(tmp_path, 96)
    assert report["role"] == "paper"
    assert report["campaign"] == "independent"
    assert report["n"] == 96
    assert report["anneal_hits"] == 40
    assert report["crest_hits"] == 30
    assert report["pairing"] == "run i with run i"
    assert report["anneal_wilson_95"][0] < 40 / 96 < report["anneal_wilson_95"][1]
    assert report["paired_wall_ci95_6"][0] <= float(report["paired_median_s"])
    assert float(report["paired_median_s"]) <= report["paired_wall_ci95_6"][1]
    assert report["bootstrap_seed"] == 20261026
    assert report["replicates"] == 100000


def test_summary_rejects_a_count_other_than_96(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="96"):
        summarize(tmp_path, 32)
