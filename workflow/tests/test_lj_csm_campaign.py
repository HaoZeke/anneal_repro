"""Contracts for the da7f9422 Lennard-Jones readiness boards."""

from __future__ import annotations

from pathlib import Path

from workflow.lj_csm.score import call_par2, median, wilson
from workflow.lj_csm.verdict import lj75_ready, overall_ready

ROOT = Path(__file__).resolve().parents[2]


def _gitrepo_commit() -> str:
    for line in (ROOT / "anneal" / ".gitrepo").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("commit ="):
            return line.split("=", 1)[1].strip()
    raise AssertionError("anneal/.gitrepo has no commit")


def test_vendor_pin_is_the_csm_tip():
    assert _gitrepo_commit() == "da7f942298a666843fa61118fef786a0e2b73b4c"


def test_wilson_matches_the_handoff_rounding():
    cases = (
        (72, 72, "0.949349", "1.000000"),
        (48, 48, "0.925900", "1.000000"),
        (200, 200, "0.981155", "1.000000"),
        (47, 48, "0.891008", "0.996313"),
        (100, 100, "0.963007", "1.000000"),
    )
    for hits, n, low, high in cases:
        got_low, got_high = wilson(hits, n)
        assert f"{got_low:.6f}" == low
        assert f"{got_high:.6f}" == high


def test_call_par2_charges_twice_the_budget_on_a_miss():
    assert call_par2([10.0, None], 100) == 105.0
    assert median([1.0, 4.0]) == 2.5


def test_campaign_declares_both_configs_and_the_library_path():
    text = (ROOT / "workflow" / "lj_csm" / "campaign.smk").read_text(encoding="utf-8")
    config = (ROOT / "config" / "lj_csm.yaml").read_text(encoding="utf-8")
    assert "cluster_search" in text
    assert "derived" in config and "recommended" in config
    assert "budget: 400000" in config
    assert "budget: 1000000" in config
    assert "budget: 4000000" in config
    assert "da7f942298a666843fa61118fef786a0e2b73b4c" in config
    board = (ROOT / "workflow" / "lj_csm" / "lj_board.rs").read_text(encoding="utf-8")
    assert "cluster_search::search" in board
    assert "Config::derived" in board
    assert "Config::recommended" in board


def test_lj75_ready_requires_gmin_success_and_competitive_calls():
    gmin = {"hits": 200, "n_seeds": 200, "call_par2": 58030.0}
    derived = {"name": "lj75-derived", "hits": 200, "n_seeds": 200, "call_par2": 27107.0}
    recommended = {
        "name": "lj75-recommended",
        "hits": 200,
        "n_seeds": 200,
        "call_par2": 32364.0,
    }
    assert lj75_ready([derived, recommended], gmin)
    slower = dict(recommended, call_par2=60000.0)
    assert not lj75_ready([derived, slower], gmin)
    missed = dict(derived, hits=199)
    assert not lj75_ready([missed, recommended], gmin)


def test_overall_ready_rejects_a_scientific_mismatch():
    def board(name, hits, mismatches):
        return {
            "name": name,
            "kind": "anneal",
            "hits": hits,
            "n_seeds": hits,
            "call_par2": 10.0,
            "saddle": {
                "compared": True,
                "scientific_mismatches": mismatches,
                "saddle_hits": hits,
            },
        }

    gmin = {"hits": 2, "n_seeds": 2, "call_par2": 20.0}
    names = {"lj75-derived", "lj75-recommended"}
    clean = [
        board("lj75-derived", 2, []),
        board("lj75-recommended", 2, []),
        board("lj38-derived", 2, []),
    ]
    assert overall_ready(clean, gmin, names)
    dirty = [
        board("lj75-derived", 2, []),
        board("lj75-recommended", 2, []),
        board("lj38-derived", 2, [{"seed": "1", "field": "best"}]),
    ]
    assert not overall_ready(dirty, gmin, names)
