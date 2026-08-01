#!/usr/bin/env python
"""Held-out BBOB validation for the budget-only portfolio claims.

The CUTEst census doubled as the development protocol for the portfolio, so
this script scores the same solver cells on the COCO noiseless BBOB suite,
which played no role in development. Methods, work accounting, statuses, and
the CSV schema are identical to the census shards
(``anneal/experiments/scripts/sota_cutest.py``): one integer work-unit budget,
the common f(x0) charged as one evaluation, failures scored as non-wins.

BBOB is black-box: no native gradients exist, so every method runs its
derivative-free path (``grad=None``), matching the stand-alone
``global_optimize(f, bounds, budget)`` user contract.

Run from the repository root, e.g.::

    PYTHONPATH=anneal python workflow/scripts/run_bbob_validation.py \
        --out results/bbob_validation.csv --budget 8000 \
        --dims 2,3,5,10,20 --instances 1,2,3 \
        --methods portfolio,cma_es,cma_es_ipop,bobyqa,dual_annealing,basinhopping,classical

Sharding mirrors the census: ``--shard-count/--shard-index`` split the
problem list round-robin for Slurm arrays.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

import cocoex

from experiments.scripts import sota_cutest as sc

FIELDNAMES = [
    "problem",
    "dim",
    "method",
    "seed",
    "initial",
    "best",
    "evals",
    "objective_evals",
    "grad_evals",
    "status",
]


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--budget", type=int, default=8000)
    ap.add_argument("--dims", default="2,3,5,10,20")
    ap.add_argument("--instances", default="1,2,3")
    ap.add_argument(
        "--methods",
        default="portfolio,cma_es,cma_es_ipop,bobyqa,dual_annealing,basinhopping,classical",
    )
    ap.add_argument("--shard-count", type=int, default=1)
    ap.add_argument("--shard-index", type=int, default=0)
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    dims = ",".join(str(int(d)) for d in args.dims.split(","))
    instances = ",".join(str(int(i)) for i in args.instances.split(","))
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    unknown = [m for m in methods if m not in sc.METHODS]
    if unknown:
        raise SystemExit(f"unknown methods: {unknown}")

    suite = cocoex.Suite(
        "bbob", "", f"dimensions: {dims} instance_indices: {instances}"
    )
    problems = [p.id for p in suite]
    picked = [
        pid
        for k, pid in enumerate(problems)
        if k % args.shard_count == args.shard_index
    ]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with args.out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for pid in picked:
            problem = suite.get_problem(pid)
            dim = int(problem.dimension)
            low = np.asarray(problem.lower_bounds, float)
            high = np.asarray(problem.upper_bounds, float)
            x0 = np.asarray(problem.initial_solution, float)
            # The BBOB instance index is the protocol seed: one deterministic
            # stream per (function, instance, dimension) cell for every method.
            seed = int(pid.split("_i")[1].split("_")[0])
            initial = float(problem(x0))
            for name in methods:
                counter = sc.Counter(problem, args.budget)
                row = sc.run_method_cell(
                    method_name=name,
                    method=sc.METHODS[name],
                    problem=pid,
                    dim=dim,
                    seed=seed,
                    initial=initial,
                    counter=counter,
                    low=low,
                    high=high,
                    grad=None,
                    anchor=x0,
                )
                sc._write_sota_row(writer, f, row)
                rows.append(row)
            problem.free()
    return sc._campaign_exit_code(rows)


if __name__ == "__main__":
    sys.exit(main())
