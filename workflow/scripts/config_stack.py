"""Load the campaign config the same way the Snakefile does."""

from __future__ import annotations

from pathlib import Path

import yaml
from snakemake.utils import update_config


def load_stack(paths: list[Path]) -> dict:
    merged: dict = {}
    for path in paths:
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(document, dict):
            raise SystemExit(f"config file is not a mapping: {path}")
        update_config(merged, document)
    return merged


def default_stack(root: Path, smoke: bool) -> list[Path]:
    paths = [
        root / "config" / "config.yaml",
        root / "config" / "benchmarks.yaml",
    ]
    if smoke:
        paths.append(root / "config" / "smoke.yaml")
    return paths
