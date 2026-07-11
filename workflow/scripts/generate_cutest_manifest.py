"""Generate the frozen, stratified CUTEst population for the TOMS campaign."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
from pathlib import Path

from experiments.benchmarks.cutest_runner import default_cutest_config
from experiments.scripts.run_cutest_full_suite import list_target_problems


FIELDS = ["problem", "kind", "dim", "stratum", "selection_key"]


def dimension_bin(dim: int) -> str:
    if dim <= 3:
        return "1_3"
    if dim <= 10:
        return "4_10"
    return "11_30"


def selection_key(seed: str, problem: str) -> str:
    return hashlib.sha256(f"{seed}:{problem}".encode()).hexdigest()


def manifest_rows(targets, seed: str, per_stratum: int):
    strata = {}
    for target in targets:
        stratum = f"{target.kind[0]}_{dimension_bin(target.dim)}"
        row = {
            "problem": target.name,
            "kind": target.kind,
            "dim": target.dim,
            "stratum": stratum,
            "selection_key": selection_key(seed, target.name),
        }
        strata.setdefault(stratum, []).append(row)
    selected = []
    for stratum in sorted(strata):
        rows = sorted(strata[stratum], key=lambda row: row["selection_key"])
        selected.extend(rows[:per_stratum])
    return selected


def render(rows) -> str:
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--census-out", type=Path, required=True)
    parser.add_argument("--seed", default="anneal-toms-v1")
    parser.add_argument("--per-stratum", type=int, default=10)
    parser.add_argument("--dim-cap", type=int, default=30)
    parser.add_argument("--bench-root", default=None)
    parser.add_argument("--pycutest-cache", default=None)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.per_stratum < 1:
        parser.error("--per-stratum must be positive")

    config = default_cutest_config(args.bench_root, cache_dir=args.pycutest_cache)
    targets = list_target_problems(args.dim_cap, config=config)
    census = [
        {
            "problem": target.name,
            "kind": target.kind,
            "dim": target.dim,
            "stratum": f"{target.kind[0]}_{dimension_bin(target.dim)}",
            "selection_key": selection_key(args.seed, target.name),
        }
        for target in targets
    ]
    expected_manifest = render(manifest_rows(targets, args.seed, args.per_stratum))
    expected_census = render(census)

    if args.check:
        if args.out.read_text() != expected_manifest:
            raise SystemExit(
                f"manifest differs from deterministic selection: {args.out}"
            )
        if args.census_out.read_text() != expected_census:
            raise SystemExit(
                f"candidate census differs from CUTEst metadata: {args.census_out}"
            )
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.census_out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(expected_manifest)
    args.census_out.write_text(expected_census)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
