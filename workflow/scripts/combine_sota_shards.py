"""Combine status-bearing SOTA shards without dropping failed cells."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from experiments.scripts.sota_cutest import FIELDNAMES


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--methods", required=True)
    parser.add_argument("--seeds", required=True, type=int)
    parser.add_argument("--max-problems", required=True, type=int)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    methods = [method.strip() for method in args.methods.split(",") if method.strip()]
    if not methods or len(methods) != len(set(methods)):
        parser.error("--methods must contain distinct method names")
    with args.manifest.open(newline="", encoding="utf-8") as stream:
        problems = [row["problem"] for row in csv.DictReader(stream)][
            : args.max_problems
        ]
    if not problems or len(problems) != len(set(problems)):
        raise ValueError("manifest must contain distinct problems")

    rows = {}
    for path in args.csv:
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != FIELDNAMES:
                raise ValueError(f"{path} has unexpected fields: {reader.fieldnames}")
            for row in reader:
                key = (row["problem"], row["method"], row["seed"])
                evals = int(row["evals"])
                objective_evals = int(row["objective_evals"])
                grad_evals = int(row["grad_evals"])
                if (
                    min(evals, objective_evals, grad_evals) < 0
                    or evals != objective_evals + grad_evals
                ):
                    raise ValueError(f"inconsistent work accounting for {key}")
                if key in rows:
                    raise ValueError(f"duplicate SOTA cell: {key}")
                rows[key] = row
    expected = {
        (problem, method, str(seed))
        for problem in problems
        for seed in range(args.seeds)
        for method in methods
    }
    actual = set(rows)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(
            f"incomplete SOTA matrix: {len(missing)} missing, {len(extra)} extra; "
            f"missing sample={missing[:3]}, extra sample={extra[:3]}"
        )
    ordered = sorted(
        rows.values(), key=lambda row: (row["problem"], int(row["seed"]), row["method"])
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    print(f"Wrote {len(ordered)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
