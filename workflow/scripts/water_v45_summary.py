#!/usr/bin/env python3
"""Hits, wall medians, and exact McNemar tests for water seeds 0-191."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from workflow.scripts.water_independent_summary import _hit_contrast
from workflow.scripts.water_v7_summary import even_median_decimal

ROOT = Path(__file__).resolve().parents[2]
COUNT = 192
ARMS = {
    "anneal": ROOT / "results/molecular/h2o6/independent/anneal",
    "polish_fair": ROOT / "results/molecular/h2o6/independent/polish-fair",
    "crest": ROOT / "results/molecular/h2o6/independent/crest",
    "crest_fair": ROOT / "results/molecular/h2o6/crest-fair",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(name: str) -> list[dict]:
    rows = []
    root = ARMS[name]
    for seed in range(COUNT):
        if name == "crest_fair":
            path = root / f"seed-{seed:04d}" / "status.json"
        else:
            path = root / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row.get('seed')}")
        if not isinstance(row["hit"], bool):
            raise SystemExit(f"{path} hit is {row['hit']!r}")
        rows.append(row)
    return rows


def _median(rows: list[dict]) -> str:
    return format(even_median_decimal([Decimal(str(row["wall_seconds"])) for row in rows]), "f")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    loaded = {name: _rows(name) for name in ARMS}
    pairs = {
        "crest_fair_vs_crest": _hit_contrast(
            loaded["crest_fair"], loaded["crest"], first_arm="crest-fair", second_arm="plain CREST"
        ),
        "crest_fair_vs_polish_fair": _hit_contrast(
            loaded["crest_fair"],
            loaded["polish_fair"],
            first_arm="crest-fair",
            second_arm="budget-fair anneal polish",
        ),
        "anneal_vs_crest": _hit_contrast(
            loaded["anneal"], loaded["crest"], first_arm="anneal", second_arm="CREST"
        ),
    }
    pairs["crest_fair_vs_crest"]["difference"] = "crest-fair minus plain CREST"
    pairs["crest_fair_vs_polish_fair"]["difference"] = "crest-fair minus budget-fair anneal polish"
    pairs["anneal_vs_crest"]["difference"] = "anneal default minus plain CREST"
    report = {
        "arms": {
            name: {"hits": sum(1 for row in rows if row["hit"]), "n": COUNT, "wall_median_s": _median(rows)}
            for name, rows in loaded.items()
        },
        "n": COUNT,
        "pairs": pairs,
        "rule": "water_cell, water_budget_extend, water_crest_fair",
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
