"""Readiness of the da7f9422 Lennard-Jones boards against this host's GMIN."""

from __future__ import annotations

import json
from pathlib import Path


def lj75_ready(summaries: list[dict], gmin: dict) -> bool:
    """Match GMIN's success rate, with call PAR-2 at or below GMIN."""
    if not summaries:
        return False
    gmin_hits = int(gmin["hits"])
    gmin_n = int(gmin["n_seeds"])
    gmin_par2 = float(gmin["call_par2"])
    if gmin_n <= 0:
        return False
    for summary in summaries:
        if int(summary["n_seeds"]) != gmin_n:
            return False
        if int(summary["hits"]) / int(summary["n_seeds"]) != gmin_hits / gmin_n:
            return False
        if float(summary["call_par2"]) > gmin_par2:
            return False
    return True


def overall_ready(anneal: list[dict], gmin: dict, lj75_names: set[str]) -> bool:
    lj75 = [summary for summary in anneal if summary["name"] in lj75_names]
    if not lj75_ready(lj75, gmin):
        return False
    for summary in anneal:
        saddle = summary["saddle"]
        if not saddle.get("compared"):
            return False
        if saddle["scientific_mismatches"]:
            return False
        if int(summary["hits"]) != int(saddle["saddle_hits"]):
            return False
    return True


def load_summary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
