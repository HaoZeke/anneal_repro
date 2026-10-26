"""Recompute the v7 water summary from the committed window CSVs.

The bootstrap is the one recorded in repro.yaml: Python random.Random,
randrange on the index, the even-count median, and the Hyndman-Fan type 7
percentile of 100000 replicate medians. A mismatch with the recorded
interval is a failed reproduction, not a new result.
"""

from __future__ import annotations

import csv
import math
import random
from decimal import Decimal
from pathlib import Path


WILSON_Z = 1.959963984540054
REPLICATES = 100_000


def even_median(values: list[float]) -> float:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise ValueError("median of an empty sample")
    if count % 2 == 1:
        return ordered[count // 2]
    return (ordered[count // 2 - 1] + ordered[count // 2]) / 2.0


def even_median_decimal(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise ValueError("median of an empty sample")
    if count % 2 == 1:
        return ordered[count // 2]
    return (ordered[count // 2 - 1] + ordered[count // 2]) / Decimal(2)


def quantile_type7(ordered: list[float], probability: float) -> float:
    """Hyndman-Fan type 7, the R and numpy default quantile."""
    count = len(ordered)
    if count == 0:
        raise ValueError("quantile of an empty sample")
    if count == 1:
        return ordered[0]
    position = 1.0 + (count - 1) * probability
    lower = math.floor(position)
    fraction = position - lower
    if lower < 1:
        return ordered[0]
    if lower >= count:
        return ordered[-1]
    left = ordered[lower - 1]
    right = ordered[lower]
    return left + fraction * (right - left)


def wilson(successes: int, total: int, z_value: float = WILSON_Z) -> tuple[float, float]:
    if total <= 0:
        raise ValueError("Wilson interval needs a positive count")
    phat = successes / total
    denom = 1.0 + z_value * z_value / total
    centre = phat + z_value * z_value / (2.0 * total)
    margin = z_value * math.sqrt((phat * (1.0 - phat) + z_value * z_value / (4.0 * total)) / total)
    return (centre - margin) / denom, (centre + margin) / denom


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _by_seed(rows: list[dict[str, str]], key: str) -> dict[int, dict[str, str]]:
    return {int(row[key]): row for row in rows}


def paired_differences(
    root: Path,
) -> tuple[list[float], list[Decimal], list[int]]:
    """Differences ordered by window, then seed. Float copies feed the bootstrap."""
    windows = ("window1", "window2", "window3")
    floats: list[float] = []
    exact: list[Decimal] = []
    calls: list[int] = []
    for name in windows:
        anneal = _by_seed(_rows(root / f"{name}-anneal-gfn2-good-turing.csv"), "seed")
        crest = _by_seed(_rows(root / f"{name}-crest-cap4000.csv"), "run")
        if set(anneal) != set(crest):
            raise ValueError(f"{name} anneal and CREST seeds differ")
        for seed in range(0, 32):
            difference = Decimal(anneal[seed]["wall_s"]) - Decimal(crest[seed]["wall_s"])
            exact.append(difference)
            floats.append(float(difference))
            calls.append(int(anneal[seed]["force_calls"]))
    return floats, exact, calls


def _bootstrap(draws: list[list[float]], seed: int) -> tuple[float, float, int]:
    generator = random.Random(seed)
    count = len(draws)
    medians = []
    nonnegative = 0
    for _ in range(REPLICATES):
        sample: list[float] = []
        for _draw in range(count):
            sample.extend(draws[generator.randrange(count)])
        median = even_median(sample)
        medians.append(median)
        if median >= 0:
            nonnegative += 1
    medians.sort()
    return (
        quantile_type7(medians, 0.025),
        quantile_type7(medians, 0.975),
        nonnegative,
    )


def _round6(value: float) -> float:
    return float(f"{value:.6f}")


def summarize(root: Path) -> dict:
    differences, exact, calls = paired_differences(root)
    if len(differences) != 96:
        raise ValueError(f"expected 96 paired differences, got {len(differences)}")
    by_seed = [
        [differences[window * 32 + seed] for window in range(3)] for seed in range(32)
    ]
    exact_by_seed = [
        [exact[window * 32 + seed] for window in range(3)] for seed in range(32)
    ]
    primary_low, primary_high, primary_nonneg = _bootstrap(
        [[value] for value in differences], 20261026
    )
    clustered_low, clustered_high, clustered_nonneg = _bootstrap(by_seed, 20261027)
    per_seed = [even_median(values) for values in by_seed]
    per_seed_exact = [even_median_decimal(values) for values in exact_by_seed]
    per_low, per_high, per_nonneg = _bootstrap([[value] for value in per_seed], 20261028)
    full = [differences[index] for index, call in enumerate(calls) if call == 4000]
    full_exact = [exact[index] for index, call in enumerate(calls) if call == 4000]
    full_low, full_high, full_nonneg = _bootstrap([[value] for value in full], 20261026)
    hits = 0
    anneal_rows = _rows(root / "window1-anneal-gfn2-good-turing.csv")
    for row in anneal_rows:
        if row["hit"] == "1":
            hits += 1
    low, high = wilson(hits, len(anneal_rows))
    walls = [Decimal(row["wall_s"]) for row in anneal_rows]
    return {
        "n_pairs": len(differences),
        "median_s": even_median_decimal(exact),
        "primary": {
            "low": primary_low,
            "high": primary_high,
            "nonnegative": primary_nonneg,
            "low6": _round6(primary_low),
            "high6": _round6(primary_high),
        },
        "clustered": {
            "low": clustered_low,
            "high": clustered_high,
            "nonnegative": clustered_nonneg,
            "low6": _round6(clustered_low),
            "high6": _round6(clustered_high),
        },
        "per_seed_median": {
            "median_s": even_median_decimal(per_seed_exact),
            "low": per_low,
            "high": per_high,
            "nonnegative": per_nonneg,
            "low6": _round6(per_low),
            "high6": _round6(per_high),
        },
        "full_budget": {
            "n": len(full),
            "median_s": even_median_decimal(full_exact),
            "low": full_low,
            "high": full_high,
            "nonnegative": full_nonneg,
            "low6": _round6(full_low),
            "high6": _round6(full_high),
        },
        "window1_default_hits": hits,
        "window1_default_n": len(anneal_rows),
        "window1_wilson": (low, high),
        "window1_median_wall_s": even_median_decimal(walls),
    }


def assert_matches_repro(summary: dict, repro: dict) -> None:
    """Fail closed when the recomputed interval disagrees with repro.yaml."""
    bootstrap = repro["analysis"]["bootstrap"]
    checks = (
        ("primary", bootstrap["primary"], "result_s"),
        ("clustered", bootstrap["clustered"], "result_s"),
        ("per_seed_median", bootstrap["per_seed_median"], "result_s"),
        ("full_budget", bootstrap["full_budget_only"], "result_s"),
    )
    for key, recorded, result_key in checks:
        got = summary[key]
        expected = recorded[result_key]
        observed = (got["low"], got["high"])
        for side, left, right in zip(("low", "high"), observed, expected, strict=True):
            if not math.isclose(float(left), float(right), rel_tol=0.0, abs_tol=1e-9):
                raise SystemExit(
                    f"{key} {side} {left} does not match repro.yaml {right}"
                )
        if got["nonnegative"] != recorded["nonnegative_replicates"]:
            raise SystemExit(
                f"{key} nonnegative replicates {got['nonnegative']} "
                f"!= {recorded['nonnegative_replicates']}"
            )
    if summary["per_seed_median"]["median_s"] != Decimal(str(bootstrap["per_seed_median"]["median_s"])):
        raise SystemExit("per-seed median does not match repro.yaml")
    if summary["full_budget"]["median_s"] != Decimal(str(bootstrap["full_budget_only"]["median_s"])):
        raise SystemExit("full-budget median does not match repro.yaml")
    if summary["full_budget"]["n"] != bootstrap["full_budget_only"]["n"]:
        raise SystemExit("full-budget pair count does not match repro.yaml")
    if summary["median_s"] != Decimal("-0.2252945"):
        raise SystemExit(f"96-pair median {summary['median_s']} is not the published value")
    if summary["window1_default_hits"] != 23 or summary["window1_default_n"] != 32:
        raise SystemExit(
            "window 1 default hits "
            f"{summary['window1_default_hits']}/{summary['window1_default_n']} "
            "are not the published 23/32"
        )
    if summary["window1_median_wall_s"] != Decimal("12.802155"):
        raise SystemExit(
            f"window 1 median wall {summary['window1_median_wall_s']} is not 12.802155"
        )
    low, high = summary["window1_wilson"]
    if not math.isclose(low, 0.546254905741, rel_tol=0.0, abs_tol=1e-12):
        raise SystemExit(f"window 1 Wilson low {low} does not match the published value")
    if not math.isclose(high, 0.844354195023, rel_tol=0.0, abs_tol=1e-12):
        raise SystemExit(f"window 1 Wilson high {high} does not match the published value")
