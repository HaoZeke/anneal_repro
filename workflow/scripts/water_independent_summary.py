"""Hits, walls, and paired intervals for the independent water sample.

water_campaign independent runs seeds 0 through 95 once each for the
default anneal arm and the polish arm (WATER_POLISH_EXTERNAL=1), and
pairs each with the same CREST run i. Wilson intervals use all 96 trials.
The wall bootstrap draws one of those 96 differences per replicate:
Python random.Random(20261026), 100000 replicates, the even-count median,
Hyndman-Fan type 7. paired_* is the default arm minus CREST. The polish
arm has its own paired wall interval from the same seed.

Each anneal arm also has a paired test on the hit bits. The exact McNemar
p-value is the two-sided exact binomial tail on the discordant pairs at
p=0.5, which is scipy.stats.binomtest for that coin. The 95% interval of
the hit-rate difference (anneal minus CREST) is Newcombe's 1998 method 10:
Wilson margins at the same z as the campaign Wilson, and the phi
coefficient with Newcombe's n/2 adjustment of a positive covariance. The
v7 repeated windows are a legacy check and are not this sample.
"""

from __future__ import annotations

import argparse
import json
import math
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.water_v7_summary import (
    WILSON_Z,
    _bootstrap,
    even_median_decimal,
    wilson,
)

GATE = "0.784112"
START = "faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a"
BOOTSTRAP_SEED = 20261026
REPLICATES = 100000
# water_hexamer prints one of these when WATER_POLISH_EXTERNAL=1. "none"
# is the default arm. inside means the search was already inside the gate.
POLISH_OUTCOMES = ("inside", "crest+lbfgs", "lbfgs")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, arm: str, count: int) -> list[dict]:
    rows = []
    for seed in range(count):
        path = root / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        if row.get("window") != "independent" or row.get("arm") != arm:
            raise SystemExit(f"{path} window/arm is {row.get('window')}/{row.get('arm')}")
        if int(row["budget"]) != 4000:
            raise SystemExit(f"{path} budget is {row['budget']}")
        rows.append(row)
    return rows


def _round6(value: float) -> float:
    return float(f"{value:.6f}")


def mcnemar_exact_p(anneal_only: int, crest_only: int) -> float:
    """Two-sided exact McNemar p-value.

    Discordant pairs are a coin under the null. The p-value is twice the
    lower binomial tail at p=0.5, capped at 1. That is the exact test
    scipy.stats.binomtest reports for this coin, including the n=0 case.
    """
    if anneal_only < 0 or crest_only < 0:
        raise ValueError("discordant counts must be non-negative")
    discordant = anneal_only + crest_only
    if discordant == 0:
        return 1.0
    smaller = min(anneal_only, crest_only)
    tail = sum(math.comb(discordant, index) for index in range(smaller + 1))
    probability = Fraction(2 * tail, 1 << discordant)
    if probability > 1:
        return 1.0
    return float(probability)


def newcombe_paired(
    both: int, anneal_only: int, crest_only: int, neither: int
) -> tuple[float, float]:
    """Newcombe 1998 method 10 for the paired hit-rate difference.

    The difference is the anneal marginal minus the CREST marginal. Wilson
    limits use the campaign z. A positive covariance is reduced by n/2 and
    then floored at 0, which is Newcombe's adjustment; a negative covariance
    is left as it is. Phi is 0 when a marginal total is 0. The 37-patient
    table (10, 5, 2, 20) is the check: (-0.064392605071, 0.221116017896).
    """
    counts = (both, anneal_only, crest_only, neither)
    if any(count < 0 for count in counts):
        raise ValueError("contingency counts must be non-negative")
    total = sum(counts)
    if total <= 0:
        raise ValueError("Newcombe interval needs a positive count")
    anneal_hits = both + anneal_only
    crest_hits = both + crest_only
    anneal_rate = anneal_hits / total
    crest_rate = crest_hits / total
    difference = anneal_rate - crest_rate
    anneal_low, anneal_high = wilson(anneal_hits, total, WILSON_Z)
    crest_low, crest_high = wilson(crest_hits, total, WILSON_Z)
    marginal_product = (
        anneal_hits * (crest_only + neither) * crest_hits * (anneal_only + neither)
    )
    if marginal_product == 0:
        phi = 0.0
    else:
        covariance = both * neither - anneal_only * crest_only
        if covariance > 0:
            covariance = max(covariance - total / 2.0, 0.0)
        phi = covariance / math.sqrt(marginal_product)
    lower = difference - _mover(anneal_rate - anneal_low, crest_high - crest_rate, phi)
    upper = difference + _mover(anneal_high - anneal_rate, crest_rate - crest_low, phi)
    return lower, upper


def _mover(left: float, right: float, phi: float) -> float:
    value = left * left - 2.0 * phi * left * right + right * right
    if value < 0.0:
        if value < -1e-12:
            raise SystemExit(f"Newcombe radicand {value} is negative")
        value = 0.0
    return math.sqrt(value)


def _hit_contrast(
    first_rows: list[dict],
    second_rows: list[dict],
    *,
    first_arm: str,
    second_arm: str,
) -> dict:
    """Discordant counts are first-arm-only and second-arm-only.

    The names are the arms passed in. A later comparison must not reuse
    anneal/CREST labels for a different pair.
    """
    both = first_only = second_only = neither = 0
    for first_row, second_row in zip(first_rows, second_rows, strict=True):
        if int(first_row["seed"]) != int(second_row["seed"]):
            raise SystemExit(
                f"pair seeds differ: {first_row['seed']} and {second_row['seed']}"
            )
        first_hit = first_row["hit"]
        second_hit = second_row["hit"]
        if first_hit and second_hit:
            both += 1
        elif first_hit:
            first_only += 1
        elif second_hit:
            second_only += 1
        else:
            neither += 1
    total = both + first_only + second_only + neither
    low, high = newcombe_paired(both, first_only, second_only, neither)
    return {
        "both_hit": both,
        "difference": f"{first_arm} minus {second_arm}",
        "first_arm": first_arm,
        "first_arm_only": first_only,
        "hit_rate_difference": (first_only - second_only) / total,
        "mcnemar_exact_p": mcnemar_exact_p(first_only, second_only),
        "n": total,
        "neither_hit": neither,
        "newcombe": "Newcombe 1998 method 10",
        "newcombe_95": [low, high],
        "newcombe_95_6": [_round6(low), _round6(high)],
        "second_arm": second_arm,
        "second_arm_only": second_only,
    }


def _wall_interval(arm_rows: list[dict], crest_rows: list[dict]) -> dict:
    differences = [
        Decimal(arm["wall_seconds"]) - Decimal(crest["wall_seconds"])
        for arm, crest in zip(arm_rows, crest_rows, strict=True)
    ]
    floats = [float(value) for value in differences]
    low, high, nonnegative = _bootstrap([[value] for value in floats], BOOTSTRAP_SEED)
    return {
        "paired_median_s": format(even_median_decimal(differences), "f"),
        "paired_nonnegative_replicates": nonnegative,
        "paired_wall_ci95": [low, high],
        "paired_wall_ci95_6": [_round6(low), _round6(high)],
    }


def summarize(root: Path, count: int = 96) -> dict:
    if count != 96:
        raise SystemExit(f"independent campaign is 96 runs, got {count}")
    anneal = _rows(root, "anneal", count)
    polish = _rows(root, "polish", count)
    crest = _rows(root, "crest", count)
    starts = set()
    hardware = set()
    gates = set()
    anneal_binaries = set()
    crest_binaries = set()
    polish_outcomes: dict[str, int] = {name: 0 for name in POLISH_OUTCOMES}
    for row in anneal:
        if row.get("external_polish") not in {"", "none"}:
            raise SystemExit(f"seed {row['seed']} polished")
        if not isinstance(row["hit"], bool):
            raise SystemExit(f"anneal seed {row['seed']} hit is {row['hit']!r}")
        starts.add(row["start_sha256"])
        hardware.add(row["hardware_sha256"])
        gates.add(row["isomer_gate_A"])
        anneal_binaries.add(row["binary_sha256"])
    for row in polish:
        outcome = row.get("external_polish")
        if outcome not in polish_outcomes:
            raise SystemExit(
                f"polish seed {row['seed']} external_polish is {outcome!r}"
            )
        polish_outcomes[outcome] += 1
        if not isinstance(row["hit"], bool):
            raise SystemExit(f"polish seed {row['seed']} hit is {row['hit']!r}")
        starts.add(row["start_sha256"])
        hardware.add(row["hardware_sha256"])
        gates.add(row["isomer_gate_A"])
        anneal_binaries.add(row["binary_sha256"])
    for row in crest:
        if row.get("engrad_cap_reached") is not True:
            raise SystemExit(f"CREST run {row['seed']} did not reach the engrad cap")
        if not isinstance(row["hit"], bool):
            raise SystemExit(f"CREST seed {row['seed']} hit is {row['hit']!r}")
        starts.add(row["start_sha256"])
        hardware.add(row["hardware_sha256"])
        gates.add(row["isomer_gate_A"])
        crest_binaries.add(row["binary_sha256"])
        anneal_binaries.add(row["classifier_sha256"])
    if starts != {START}:
        raise SystemExit(f"start diverged: {starts}")
    if gates != {GATE}:
        raise SystemExit(f"gate diverged: {gates}")
    if len(hardware) != 1:
        raise SystemExit(f"hardware diverged: {hardware}")
    if len(anneal_binaries) != 1:
        raise SystemExit(f"anneal binaries diverged: {anneal_binaries}")
    if len(crest_binaries) != 1:
        raise SystemExit(f"crest binaries diverged: {crest_binaries}")
    anneal_hits = sum(1 for row in anneal if row["hit"])
    polish_hits = sum(1 for row in polish if row["hit"])
    crest_hits = sum(1 for row in crest if row["hit"])
    anneal_walls = [Decimal(row["wall_seconds"]) for row in anneal]
    polish_walls = [Decimal(row["wall_seconds"]) for row in polish]
    crest_walls = [Decimal(row["wall_seconds"]) for row in crest]
    walls = _wall_interval(anneal, crest)
    polish_walls_paired = _wall_interval(polish, crest)
    anneal_low, anneal_high = wilson(anneal_hits, count, WILSON_Z)
    polish_low, polish_high = wilson(polish_hits, count, WILSON_Z)
    crest_low, crest_high = wilson(crest_hits, count, WILSON_Z)
    return {
        "anneal_binary_sha256": anneal_binaries.pop(),
        "anneal_commit": "36086e988c5a71c156ffcbde152bf321a6f5ef25",
        "anneal_hits": anneal_hits,
        "anneal_median_wall_s": format(even_median_decimal(anneal_walls), "f"),
        "anneal_seeds": f"0-{count - 1}",
        "anneal_wilson_95": [anneal_low, anneal_high],
        "bootstrap_seed": BOOTSTRAP_SEED,
        "campaign": "independent",
        "crest_binary_sha256": crest_binaries.pop(),
        "crest_command": "crest water.xyz -T 1",
        "crest_hits": crest_hits,
        "crest_median_wall_s": format(even_median_decimal(crest_walls), "f"),
        "crest_wilson_95": [crest_low, crest_high],
        "environment": "new",
        "hardware_sha256": hardware.pop(),
        "hit_pairs": {
            "anneal": _hit_contrast(anneal, crest, first_arm="anneal", second_arm="CREST"),
            "polish": _hit_contrast(polish, crest, first_arm="polish", second_arm="CREST"),
        },
        "isomer_gate_A": GATE,
        "isomer_gate_reason": (
            "half the minimum inter-reference IRA RMSD of the GFN2 "
            "relaxations on this tblite"
        ),
        "legacy_campaign": "v7",
        "n": count,
        "paired_median_s": walls["paired_median_s"],
        "paired_nonnegative_replicates": walls["paired_nonnegative_replicates"],
        "paired_wall_arm": "anneal",
        "paired_wall_ci95": walls["paired_wall_ci95"],
        "paired_wall_ci95_6": walls["paired_wall_ci95_6"],
        "pairing": "run i with run i",
        "polish_external": "WATER_POLISH_EXTERNAL=1",
        "polish_outcomes": polish_outcomes,
        "polish_hits": polish_hits,
        "polish_median_wall_s": format(even_median_decimal(polish_walls), "f"),
        "polish_paired_median_s": polish_walls_paired["paired_median_s"],
        "polish_paired_nonnegative_replicates": polish_walls_paired[
            "paired_nonnegative_replicates"
        ],
        "polish_paired_wall_ci95": polish_walls_paired["paired_wall_ci95"],
        "polish_paired_wall_ci95_6": polish_walls_paired["paired_wall_ci95_6"],
        "polish_seeds": f"0-{count - 1}",
        "polish_wilson_95": [polish_low, polish_high],
        "replicates": REPLICATES,
        "role": "paper",
        "scored_start": "absent; v7 e03358dd cannot be recovered",
        "scored_start_sha256": "e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647",
        "start_sha256": START,
        "status": "produced-by-rule",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--count", type=int, default=96)
    args = parser.parse_args()
    payload, digest = shared_hardware_payload()
    report = summarize(args.root, args.count)
    if report["hardware_sha256"] != digest:
        raise SystemExit("status hardware digest disagrees with this machine")
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.summary.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
