"""Legacy check: hits and walls for the repeated v7 water windows.

The paper sample is water_campaign independent. This module stays so the
repeated-window design can be recomputed. It is not the paper sample:
v7 runs the same 32 anneal seeds three times.

v7 window 1 is one execution of seeds 0-31. Windows 2 and 3 repeat that
queue: same seeds, same start, same budget. A window is a time slot.
Anneal seeds StdRng from the ensemble index only, so a window does not
change the search and the hit repeats. CREST does not read that index.
Each execution draws OS entropy, so each window is a new MD sample.

Wilson intervals for an anneal arm use the 32 seeds. A Wilson interval
on 96 would treat those repeated outcomes as new trials. The 96-pair
bootstrap is the v7 primary (Python random.Random 20261026, one draw per
pair, 100000 replicates, Hyndman-Fan type 7) and it is three looks at
those seeds. The clustered bootstrap (20261027) resamples the 32 seeds
and keeps all three window differences. The per-seed-median bootstrap
(20261028) takes the middle of each seed's three differences. A pair is
anneal wall_seconds minus the CREST process wall, same window and seed,
ordered by window then seed.
"""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.water_v7_summary import (
    WILSON_Z,
    _bootstrap,
    even_median,
    even_median_decimal,
    wilson,
)

WINDOWS = ("window1", "window2", "window3")
ANNEAL_ARMS = ("anneal", "polish")
GATE = "0.784112"
START = "faaba2431950230f1c57c5bfed88889e2636ed05d5f8cd1ad142ccec8838c99a"
PAIRS = 96
SEEDS = 32
WINDOW_DEFINITION = (
    "A window is a time slot. Seeds 0-31, the start file, and budget 4000 "
    "are the same in every window, which is how v7 defined windows. Anneal "
    "seeds StdRng from the ensemble index only. CREST ignores that index "
    "and reads OS entropy."
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, window: str, arm: str) -> list[dict]:
    rows = []
    for seed in range(SEEDS):
        path = root / window / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        if row.get("window") != window or row.get("arm") != arm:
            raise SystemExit(f"{path} window/arm is {row.get('window')}/{row.get('arm')}")
        rows.append(row)
    return rows


def _round6(value: float) -> float:
    return float(f"{value:.6f}")


def _wilson_pair(hits: int, total: int) -> list[float]:
    low, high = wilson(hits, total, WILSON_Z)
    return [low, high]


def _ci(low: float, high: float, nonnegative: int, seed: int) -> dict:
    return {
        "high": high,
        "high6": _round6(high),
        "low": low,
        "low6": _round6(low),
        "nonnegative_replicates": nonnegative,
        "replicates": 100000,
        "seed": seed,
    }


def _paired(anneal_walls: list[Decimal], crest_walls: list[Decimal]) -> dict:
    differences = [left - right for left, right in zip(anneal_walls, crest_walls)]
    if len(differences) != PAIRS:
        raise SystemExit(f"expected {PAIRS} paired differences")
    floats = [float(value) for value in differences]
    by_seed = [[floats[window * SEEDS + seed] for window in range(3)] for seed in range(SEEDS)]
    exact_by_seed = [
        [differences[window * SEEDS + seed] for window in range(3)] for seed in range(SEEDS)
    ]
    primary_low, primary_high, primary_nonneg = _bootstrap(
        [[value] for value in floats], 20261026
    )
    clustered_low, clustered_high, clustered_nonneg = _bootstrap(by_seed, 20261027)
    per_seed = [even_median(values) for values in by_seed]
    per_exact = [even_median_decimal(values) for values in exact_by_seed]
    per_low, per_high, per_nonneg = _bootstrap([[value] for value in per_seed], 20261028)
    return {
        "clustered": _ci(clustered_low, clustered_high, clustered_nonneg, 20261027),
        "clustered_note": (
            "Resample the 32 seeds and keep all three window differences of each draw."
        ),
        "median_s": format(even_median_decimal(differences), "f"),
        "n_pairs": PAIRS,
        "per_seed_median": _ci(per_low, per_high, per_nonneg, 20261028),
        "per_seed_median_s": format(even_median_decimal(per_exact), "f"),
        "per_seed_median_note": "Middle of each seed's three differences, then bootstrap those 32.",
        "primary": _ci(primary_low, primary_high, primary_nonneg, 20261026),
        "primary_note": (
            "v7's deciding interval. It draws from 96 pairs that are three looks "
            "at the same 32 seeds, so it is not an interval on 96 independent anneal runs."
        ),
    }


def _repeated_hits(groups: list[list[dict]]) -> dict:
    maps = [{int(row["seed"]): row["hit"] is True for row in group} for group in groups]
    differ = [seed for seed in range(SEEDS) if len({item[seed] for item in maps}) != 1]
    per_window = [sum(item.values()) for item in maps]
    return {
        "hits_per_window": per_window,
        "outcomes_repeat": differ == [],
        "seeds_that_differ": differ,
    }


def _arm_report(anneal: list[dict], crest: list[dict]) -> dict:
    anneal_groups = [anneal[index * SEEDS : (index + 1) * SEEDS] for index in range(3)]
    crest_groups = [crest[index * SEEDS : (index + 1) * SEEDS] for index in range(3)]
    for group in anneal_groups + crest_groups:
        if [int(row["seed"]) for row in group] != list(range(SEEDS)):
            raise SystemExit("pairs are not ordered by window, then seed")
    anneal_repeat = _repeated_hits(anneal_groups)
    hits = anneal_repeat["hits_per_window"][0] if anneal_repeat["outcomes_repeat"] else None
    crest_hits = [sum(1 for row in group if row["hit"] is True) for group in crest_groups]
    anneal_walls = [Decimal(row["wall_seconds"]) for row in anneal]
    crest_walls = [Decimal(row["wall_seconds"]) for row in crest]
    return {
        "crest_hits_96": sum(crest_hits),
        "crest_hits_per_window": crest_hits,
        "crest_median_wall_s": format(even_median_decimal(crest_walls), "f"),
        "crest_median_wall_s_per_window": [
            format(even_median_decimal([Decimal(row["wall_seconds"]) for row in group]), "f")
            for group in crest_groups
        ],
        "crest_wilson_95_on_96": _wilson_pair(sum(crest_hits), PAIRS),
        "crest_wilson_95_per_window": [
            _wilson_pair(count, SEEDS) for count in crest_hits
        ],
        "crest_wilson_note": (
            "CREST ignores the ensemble index, so the three windows are independent "
            "MD samples. The per-window intervals match v7 and use 32. The interval "
            "on 96 pools those samples."
        ),
        "hits_on_32": hits,
        "hits_per_window": anneal_repeat["hits_per_window"],
        "outcomes_repeat_across_windows": anneal_repeat["outcomes_repeat"],
        "seeds_that_differ": anneal_repeat["seeds_that_differ"],
        "median_wall_s": format(even_median_decimal(anneal_walls), "f"),
        "median_wall_s_per_window": [
            format(even_median_decimal([Decimal(row["wall_seconds"]) for row in group]), "f")
            for group in anneal_groups
        ],
        "paired": _paired(anneal_walls, crest_walls),
        "unique_seeds": SEEDS,
        "wilson_95_on_32": None if hits is None else _wilson_pair(hits, SEEDS),
        "wilson_note": (
            "The three windows repeat the same 32 anneal outcomes. Wilson uses 32. "
            "An interval on 96 would overstate the sample."
        ),
    }


def summarize(root: Path) -> dict:
    crest_rows = []
    anneal_rows = {arm: [] for arm in ANNEAL_ARMS}
    per_window = []
    starts = set()
    hardware = set()
    gates = set()
    anneal_binaries = set()
    crest_binaries = set()
    for window in WINDOWS:
        crest = _rows(root, window, "crest")
        crest_rows.extend(crest)
        window_row = {
            "crest_hits": sum(1 for row in crest if row["hit"] is True),
            "window": window,
        }
        for arm in ANNEAL_ARMS:
            rows = _rows(root, window, arm)
            anneal_rows[arm].extend(rows)
            window_row[f"{arm}_hits"] = sum(1 for row in rows if row["hit"] is True)
            window_row[f"{arm}_median_wall_s"] = format(
                even_median_decimal([Decimal(row["wall_seconds"]) for row in rows]), "f"
            )
            for row in rows:
                if arm == "polish" and row.get("external_polish") in {"", "none"}:
                    raise SystemExit(f"{window} polish seed {row['seed']} did not polish")
                if arm == "anneal" and row.get("external_polish") not in {"", "none"}:
                    raise SystemExit(f"{window} default seed {row['seed']} polished")
                anneal_binaries.add(row["binary_sha256"])
        window_row["crest_median_wall_s"] = format(
            even_median_decimal([Decimal(row["wall_seconds"]) for row in crest]), "f"
        )
        per_window.append(window_row)
        for row in crest:
            crest_binaries.add(row["binary_sha256"])
            anneal_binaries.add(row["classifier_sha256"])
        for row in crest + anneal_rows["anneal"][-SEEDS:] + anneal_rows["polish"][-SEEDS:]:
            starts.add(row["start_sha256"])
            hardware.add(row["hardware_sha256"])
            gates.add(row["isomer_gate_A"])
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
    compared = {}
    for arm in ANNEAL_ARMS:
        if len(anneal_rows[arm]) != PAIRS or len(crest_rows) != PAIRS:
            raise SystemExit("expected 96 pairs")
        compared[arm] = _arm_report(anneal_rows[arm], crest_rows)
    return {
        "anneal_binary_sha256": anneal_binaries.pop(),
        "anneal_commit": "36086e988c5a71c156ffcbde152bf321a6f5ef25",
        "arms": compared,
        "crest_binary_sha256": crest_binaries.pop(),
        "crest_command": "crest water.xyz -T 1",
        "environment": "new",
        "hardware_sha256": hardware.pop(),
        "isomer_gate_A": GATE,
        "isomer_gate_reason": (
            "half the minimum inter-reference IRA RMSD of the GFN2 "
            "relaxations on this tblite"
        ),
        "n_pairs": PAIRS,
        "n_unique_seeds": SEEDS,
        "paper_campaign": "independent",
        "role": "legacy",
        "polish_commit": "876a2d92d0594225054eb37679918a42dd23badb",
        "replicates": 100000,
        "scored_start": "absent; v7 e03358dd cannot be recovered",
        "scored_start_sha256": "e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647",
        "start_sha256": START,
        "status": "produced-by-rule",
        "window_definition": WINDOW_DEFINITION,
        "windows": list(WINDOWS),
        "per_window": per_window,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    args = parser.parse_args()
    payload, digest = shared_hardware_payload()
    report = summarize(args.root)
    if report["hardware_sha256"] != digest:
        raise SystemExit("status hardware digest disagrees with this machine")
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    args.summary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.summary.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
