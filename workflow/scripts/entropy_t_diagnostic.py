"""Temperature-trajectory table and the seed-by-seed reference comparison."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from workflow.scripts.seal_job import job_fields, seal

# config_digest and hops are the anneal commit. On 36086e98, recommended
# and derived set continuous_symmetry to Measure {interval: 10, reseed_hops: 5}.
# Reference v2 hashes the same document with that field Off. The digest and the
# hop count follow. They are not a mis-resolved preset.
COMPARE_FIELDS = (
    "n",
    "seed",
    "budget",
    "reference",
    "tol",
    "config",
    "occupancy_temperature",
    "charged",
    "best",
    "hit",
    "force_to_hit",
)
FLOAT_FIELDS = {"reference", "tol", "best"}
BEST_ABS = 5e-13


def _cell(value) -> str:
    if value is None:
        return ""
    return str(value)


def _same(field: str, reference: str, rule: str) -> bool:
    if reference == rule:
        return True
    if field in FLOAT_FIELDS:
        try:
            return abs(float(reference) - float(rule)) <= BEST_ABS
        except ValueError:
            return False
    if field in {"hit", "occupancy_temperature"}:
        return reference.lower() == rule.lower()
    return False


def _par2(rows: list[dict]) -> float:
    total = 0.0
    for row in rows:
        budget = int(row["budget"])
        if row["hit"].lower() == "true" and row["force_to_hit"] != "":
            total += int(row["force_to_hit"])
        else:
            total += 2 * budget
    return total / len(rows)


def compare_seed(reference: dict[str, str], rule: dict[str, str]) -> list[tuple[str, str, str]]:
    bugs = []
    for field in COMPARE_FIELDS:
        left = reference.get(field, "")
        right = rule.get(field, "")
        if not _same(field, left, right):
            bugs.append((field, left, right))
    return bugs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seals", type=Path, nargs="+", required=True)
    parser.add_argument("--reference-summary", type=Path, required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    rules: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for seal_path in args.seals:
        row_path = seal_path.with_name("row.csv")
        rows = list(csv.DictReader(row_path.open(encoding="utf-8")))
        if len(rows) != 1:
            raise SystemExit(f"{row_path} has {len(rows)} rows, expected 1")
        row = rows[0]
        system = f"lj{row['n']}"
        rules[(system, row["config"], "entropy" if row["occupancy_temperature"] == "True" else "fixed", row["seed"])] = row
    reference_rows: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for path in sorted(args.reference_summary.parent.glob("per-seed-*.csv")):
        # per-seed-<preset>-<arm>-lj<n>.csv
        parts = path.stem.split("-")
        preset, arm, size = parts[2], parts[3], parts[4]
        for row in csv.DictReader(path.open(encoding="utf-8")):
            reference_rows[(size, preset, arm, row["seed"])] = row
    bugs = []
    keys = sorted(set(rules) | set(reference_rows))
    for key in keys:
        system, preset, arm, seed = key
        left = reference_rows.get(key)
        right = rules.get(key)
        if left is None or right is None:
            bugs.append(
                {
                    "arm": arm,
                    "field": "seed",
                    "preset": preset,
                    "rule": "present" if right else "absent",
                    "reference": "present" if left else "absent",
                    "seed": seed,
                    "system": system,
                }
            )
            print(
                f"bug {system} {preset} {arm} seed {seed} seed "
                f"reference={'present' if left else 'absent'} rule={'present' if right else 'absent'}",
                flush=True,
            )
            continue
        for field, reference_value, rule_value in compare_seed(left, right):
            bugs.append(
                {
                    "arm": arm,
                    "field": field,
                    "preset": preset,
                    "rule": rule_value,
                    "reference": reference_value,
                    "seed": seed,
                    "system": system,
                }
            )
            print(
                f"bug {system} {preset} {arm} seed {seed} {field} "
                f"reference={reference_value} rule={rule_value}",
                flush=True,
            )
    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for (system, preset, arm, _seed), row in rules.items():
        grouped[(system, preset, arm)].append(row)
    diagnostic = []
    aggregate = []
    for key in sorted(grouped):
        system, preset, arm = key
        rows = sorted(grouped[key], key=lambda item: int(item["seed"]))
        hits = sum(row["hit"].lower() == "true" for row in rows)
        aggregate.append(
            {
                "arm": arm,
                "bug_fields": sum(
                    1
                    for bug in bugs
                    if bug["system"] == system and bug["preset"] == preset and bug["arm"] == arm
                ),
                "hits": hits,
                "n": rows[0]["n"],
                "n_seeds": len(rows),
                "par2": f"{_par2(rows):.6f}",
                "preset": preset,
                "system": system,
            }
        )
        for row in rows:
            diagnostic.append(
                {
                    "arm": arm,
                    "best": row["best"],
                    "force_to_hit": row["force_to_hit"],
                    "hit": row["hit"],
                    "hops": row["hops"],
                    "n": row["n"],
                    "preset": preset,
                    "raised": row["raised"],
                    "seed": row["seed"],
                    "system": system,
                    "temp_count": row["temp_count"],
                    "temp_max": row["temp_max"],
                    "temp_mean": row["temp_mean"],
                    "temp_min": row["temp_min"],
                }
            )
    args.small_dir.mkdir(parents=True, exist_ok=True)

    def _write(name: str, rows: list[dict]) -> None:
        path = args.small_dir / name
        if not rows:
            path.write_text("status\nempty\n", encoding="utf-8")
            return
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    _write("diagnostic.csv", diagnostic)
    _write("aggregate.csv", aggregate)
    _write("comparison.csv", bugs)
    status = {
        "bug_rows": len(bugs),
        "launched": True,
        "measurement": True,
        "config_difference": (
            "continuous_symmetry: rule Measure {interval: 10, reseed_hops: 5}; "
            "Reference v2 Off"
        ),
        "rows": aggregate,
        "seeds": len(rules),
        "status": "produced-by-rule",
    }
    (args.small_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=0,
        budget=0,
        system="lj",
        method="entropy_t_diagnostic",
        mechanism="trajectory",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(args.small_dir, None, None, fields)
    print(f"entropy_t seeds {len(rules)} bug_rows {len(bugs)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
