import csv
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]


def test_toms_campaign_uses_complete_eligible_census():
    config = yaml.safe_load((ROOT / "config" / "config.yaml").read_text())
    census_path = ROOT / config["sota_manifest"]
    rows = list(csv.DictReader(census_path.open(newline="", encoding="utf-8")))
    methods = [name for name in config["sota_methods"].split(",") if name]

    assert config["sota_manifest"] == "config/toms_cutest_census.csv"
    assert config["sota_max_problems"] == 209
    assert len(rows) == 209
    assert len({row["problem"] for row in rows}) == 209
    assert config["sota_seeds"] == 3
    assert "dmc_pop" in methods
    assert len(methods) == 13
    assert len(rows) * config["sota_seeds"] * len(methods) == 8151
