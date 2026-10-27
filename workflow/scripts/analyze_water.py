"""Paired-wall analysis for the water hexamer head-to-head.

This rule does not launch a search.

The bootstrap does not launch a search. A pair is the default anneal wall
minus the CREST wall of the same seed in the same window. The generator is
Python random.Random. The statistic is the even-count median. The interval
is the Hyndman-Fan type 7 percentile at 0.025 and 0.975.
"""

import csv
import json
import math
import random
import sys
from pathlib import Path

Z = 1.959963984540054
REPLICATES = 100000
ENERGY_TOLERANCE_EV = 5.0e-8 * 27.211386245988


def read_csv(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def wilson(successes, total, z=Z):
    if total == 0:
        return None
    p = successes / total
    den = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / den
    half = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / den
    return [centre - half, centre + half]


def even_median(values):
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        return None
    if n % 2 == 1:
        return ordered[n // 2]
    return 0.5 * (ordered[n // 2 - 1] + ordered[n // 2])


def hinge(values, pos_a, pos_b):
    ordered = sorted(values)
    return 0.5 * (ordered[pos_a - 1] + ordered[pos_b - 1])


def type7(ordered, p):
    n = len(ordered)
    if n == 1:
        return ordered[0]
    h = 1.0 + (n - 1) * p
    floor = math.floor(h)
    gamma = h - floor
    if floor >= n:
        return ordered[-1]
    if floor < 1:
        return ordered[0]
    if gamma == 0.0:
        return ordered[floor - 1]
    return (1.0 - gamma) * ordered[floor - 1] + gamma * ordered[floor]


def bootstrap_medians(draws, seed):
    rng = random.Random(seed)
    n = len(draws)
    medians = []
    nonnegative = 0
    for _ in range(REPLICATES):
        sample = [draws[rng.randrange(n)] for _ in range(n)]
        value = even_median(sample)
        medians.append(value)
        if value >= 0.0:
            nonnegative += 1
    medians.sort()
    return {
        "seed": seed,
        "n": n,
        "median": even_median(draws),
        "low": type7(medians, 0.025),
        "high": type7(medians, 0.975),
        "nonnegative_replicates": nonnegative,
        "replicates": REPLICATES,
    }


def bootstrap_clustered(by_seed, seed):
    """Resample seeds and keep every window difference of each draw."""
    rng = random.Random(seed)
    seeds = sorted(by_seed)
    medians = []
    nonnegative = 0
    width = sum(len(by_seed[item]) for item in seeds)
    for _ in range(REPLICATES):
        sample = []
        for _pick in range(len(seeds)):
            chosen = seeds[rng.randrange(len(seeds))]
            sample.extend(by_seed[chosen])
        if len(sample) != width:
            raise SystemExit("clustered draw changed the pair count")
        value = even_median(sample)
        medians.append(value)
        if value >= 0.0:
            nonnegative += 1
    medians.sort()
    flat = [value for item in seeds for value in by_seed[item]]
    return {
        "seed": seed,
        "n": width,
        "median": even_median(flat),
        "low": type7(medians, 0.025),
        "high": type7(medians, 0.975),
        "nonnegative_replicates": nonnegative,
        "replicates": REPLICATES,
    }


def fnum(text):
    if text in ("", "none", None):
        return None
    return float(text)


def inum(text):
    if text in ("", "none", None):
        return None
    return int(float(text))


def arm_summary(rows):
    walls = [float(row["wall_s"]) for row in rows]
    calls = [int(row["force_calls"]) for row in rows]
    hits = sum(row["hit"] == "1" for row in rows)
    ms = sorted((wall / call) * 1000.0 for wall, call in zip(walls, calls) if call)
    refused = sum(int(row["tblite_refused"] or 0) for row in rows)
    cold = sum(int(row["tblite_cold_retries"] or 0) for row in rows)
    cpus = {}
    for row in rows:
        cpus[row["cpu"]] = cpus.get(row["cpu"], 0) + 1
    deltas = [fnum(row.get("prism_delta_eV", "")) for row in rows]
    rmsds = [fnum(row.get("prism_rmsd_A", "")) for row in rows]
    finite_delta = [value for value in deltas if value is not None]
    finite_rmsd = [value for value in rmsds if value is not None]
    return {
        "n": len(rows),
        "hits": hits,
        "wilson": wilson(hits, len(rows)),
        "median_wall_s": even_median(walls),
        "iqr_s": hinge(walls, 24, 25) - hinge(walls, 8, 9),
        "q1_s": hinge(walls, 8, 9),
        "q3_s": hinge(walls, 24, 25),
        "ms_per_call": even_median(ms),
        "sum_wall_s": sum(walls),
        "min_wall_s": min(walls),
        "max_wall_s": max(walls),
        "min_seed": min(rows, key=lambda row: float(row["wall_s"]))["seed"],
        "max_seed": max(rows, key=lambda row: float(row["wall_s"]))["seed"],
        "refused": refused,
        "cold": cold,
        "cpu_counts": dict(sorted(cpus.items(), key=lambda item: (-item[1], int(item[0]) if item[0].isdigit() else 99))),
        "force_calls": calls,
        "saturated_false": sum(row.get("saturated") == "false" for row in rows),
        "saturated_true": sum(row.get("saturated") == "true" for row in rows),
        "calls_eq_4000": sum(call == 4000 for call in calls),
        "prism_delta_min": min(finite_delta) if finite_delta else None,
        "prism_delta_median": even_median(finite_delta) if finite_delta else None,
        "prism_delta_max": max(finite_delta) if finite_delta else None,
        "prism_rmsd_min": min(finite_rmsd) if finite_rmsd else None,
        "prism_rmsd_median": even_median(finite_rmsd) if finite_rmsd else None,
        "prism_rmsd_max": max(finite_rmsd) if finite_rmsd else None,
        "within_energy_tolerance": sum(
            value is not None and abs(value) <= ENERGY_TOLERANCE_EV for value in deltas
        ),
        "prism_rmsd_none": sum(value is None for value in rmsds),
    }


def crest_summary(rows):
    walls = [float(row["wall_s"]) for row in rows]
    hits = sum(row["inside_gate"] == "1" for row in rows)
    cpus = {}
    for row in rows:
        cpus[row["cpu"]] = cpus.get(row["cpu"], 0) + 1
    return {
        "n": len(rows),
        "hits": hits,
        "wilson": wilson(hits, len(rows)),
        "median_wall_s": even_median(walls),
        "iqr_s": hinge(walls, 24, 25) - hinge(walls, 8, 9),
        "q1_s": hinge(walls, 8, 9),
        "q3_s": hinge(walls, 24, 25),
        "ms_per_call": even_median(walls) / 4000.0 * 1000.0,
        "sum_wall_s": sum(walls),
        "min_wall_s": min(walls),
        "max_wall_s": max(walls),
        "min_run": min(rows, key=lambda row: float(row["wall_s"]))["run"],
        "max_run": max(rows, key=lambda row: float(row["wall_s"]))["run"],
        "cpu_counts": dict(sorted(cpus.items(), key=lambda item: (-item[1], int(item[0]) if str(item[0]).isdigit() else 99))),
        "frames": sorted({row["frames_scored"] for row in rows}),
        "optimized": sorted({row["optimized"] for row in rows}),
        "ira_failed_runs": sum(int(row["ira_match_failed"] or 0) > 0 for row in rows),
        "exits": sorted({row["exit"] for row in rows}),
    }


def pairs_of(anneal_rows, crest_rows):
    crest = {row["run"]: row for row in crest_rows}
    found = []
    for row in anneal_rows:
        other = crest[row["seed"]]
        found.append(
            {
                "seed": int(row["seed"]),
                "diff": float(row["wall_s"]) - float(other["wall_s"]),
                "calls": int(row["force_calls"]),
                "saturated": row.get("saturated", ""),
                "anneal_wall": float(row["wall_s"]),
                "crest_wall": float(other["wall_s"]),
            }
        )
    return found


def main():
    directory = Path(sys.argv[1])
    windows = []
    all_pairs = []
    by_seed = {}
    for number in (1, 2, 3):
        anneal = read_csv(directory / f"window{number}-anneal-gfn2-good-turing.csv")
        crest = read_csv(directory / f"window{number}-crest-cap4000.csv")
        optin_path = directory / f"window{number}-anneal-witness-tripleton.csv"
        optin = read_csv(optin_path) if optin_path.is_file() else []
        paired = pairs_of(anneal, crest)
        for item in paired:
            by_seed.setdefault(item["seed"], []).append(item["diff"])
            all_pairs.append(item)
        windows.append(
            {
                "window": number,
                "default": arm_summary(anneal),
                "optin": arm_summary(optin) if optin else None,
                "crest": crest_summary(crest),
                "paired_median": even_median([item["diff"] for item in paired]),
                "paired_negative": sum(item["diff"] < 0 for item in paired),
                "paired_positive": sum(item["diff"] > 0 for item in paired),
                "paired_zero": sum(item["diff"] == 0 for item in paired),
            }
        )
    ordered = [item["diff"] for item in all_pairs]
    primary = bootstrap_medians(ordered, 20261026)
    clustered = bootstrap_clustered(by_seed, 20261027)
    per_seed = []
    for seed, diffs in sorted(by_seed.items()):
        per_seed.append(even_median(diffs))
    per_seed_boot = bootstrap_medians(per_seed, 20261028)
    full = [item["diff"] for item in all_pairs if item["calls"] == 4000]
    retired_left_out = [item["diff"] for item in all_pairs if item["saturated"] == "false"]
    report = {
        "energy_tolerance_eV": ENERGY_TOLERANCE_EV,
        "windows": windows,
        "pairs": len(all_pairs),
        "negative": sum(value < 0 for value in ordered),
        "positive": sum(value > 0 for value in ordered),
        "zero": sum(value == 0 for value in ordered),
        "primary": primary,
        "clustered": clustered,
        "per_seed_median": {
            **per_seed_boot,
            "point": even_median(per_seed),
        },
        "force_calls_eq_4000": bootstrap_medians(full, 20261026) if full else None,
        "saturated_false": bootstrap_medians(retired_left_out, 20261026) if retired_left_out else None,
        "saturated_false_n": len(retired_left_out),
        "force_calls_eq_4000_n": len(full),
    }
    destination = Path(sys.argv[2]) if len(sys.argv) > 2 else directory / "analysis.json"
    destination.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "pairs": report["pairs"],
        "primary": report["primary"],
        "clustered": {"low": clustered["low"], "high": clustered["high"], "nonnegative": clustered["nonnegative_replicates"]},
        "per_seed": {"median": report["per_seed_median"]["point"], "low": per_seed_boot["low"], "high": per_seed_boot["high"], "nonnegative": per_seed_boot["nonnegative_replicates"]},
        "eq4000_n": len(full),
        "saturated_false_n": len(retired_left_out),
    }, indent=2))


if __name__ == "__main__":
    main()
