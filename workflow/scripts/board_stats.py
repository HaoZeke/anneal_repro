"""Recompute a handed-off board from its CSV.

The locked numbers live in the campaign file. This module only reads the CSV.
"""

from __future__ import annotations

import csv
import statistics
from decimal import Decimal
from pathlib import Path


def even_median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise ValueError("median of an empty sample")
    if count % 2 == 1:
        return ordered[count // 2]
    return (ordered[count // 2 - 1] + ordered[count // 2]) / Decimal(2)


def _hit(value: str) -> bool:
    return value in {"1", "True", "true"}


def summarize_board(path: Path, calls: str) -> dict[str, str | int]:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    if not rows:
        raise ValueError(f"empty board {path}")
    hits = 0
    scores: list[Decimal] = []
    call_values: list[Decimal] = []
    walls: list[Decimal] = []
    for row in rows:
        hit = _hit(row["hit"])
        hits += int(hit)
        budget = int(row["budget"])
        force = row.get("force_to_hit") or ""
        if hit and force != "":
            scores.append(Decimal(force))
        else:
            scores.append(Decimal(2 * budget))
        if calls == "hits":
            if hit and force != "":
                call_values.append(Decimal(force))
        elif calls == "all":
            call_values.append(Decimal(row["force_count"]))
        else:
            raise ValueError(f"unknown calls mode {calls}")
        wall = row.get("wall_seconds") or ""
        if wall != "":
            walls.append(Decimal(wall))
    count = len(rows)
    # Three decimals, half even, matching the handoff README format.
    par2 = sum(scores, Decimal(0)) / Decimal(count)
    summary: dict[str, str | int] = {
        "hits": hits,
        "n": count,
        "par2": f"{par2:.3f}",
    }
    if walls:
        exact = even_median(walls)
        summary["median_wall"] = format(exact, "f")
        # The handoff README prints statistics.median of the binary floats.
        summary["median_wall_print"] = f"{statistics.median(float(value) for value in walls):.6f}"
    if call_values:
        summary["median_calls"] = format(even_median(call_values), "f")
    return summary


def assert_board(path: Path, expect: dict) -> dict[str, str | int]:
    got = summarize_board(path, str(expect.get("calls", "hits")))
    for key, expected in expect.items():
        if key == "calls" or key == "csv" or str(key).startswith("note"):
            continue
        if key not in got:
            raise SystemExit(f"{path.name} did not produce {key}")
        if Decimal(str(got[key])) != Decimal(str(expected)):
            raise SystemExit(f"{path.name} {key}: {got[key]} != {expected}")
    return got
