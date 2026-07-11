"""Generate CSV and Org SOTA tables with paired bootstrap intervals."""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.scripts.summarize_sota import (
    DM_TAU,
    VALID_STATUSES,
    WIN_ATOL,
    WIN_RTOL,
    failure_aware_mean_ranks,
    summarize_rows,
)


FIELDS = [
    "method",
    "wins",
    "win_pct",
    "win_ci_low",
    "win_ci_high",
    "mean_rank",
    "near_best_pct",
    "near_ci_low",
    "near_ci_high",
    "median_work",
    "failures",
]


def valid(row):
    return row["status"] in VALID_STATUSES and math.isfinite(float(row["best"]))


def paired_indicators(rows, methods):
    cells = defaultdict(dict)
    for row in rows:
        cells[(row["problem"], row["seed"])][row["method"]] = row
    win = {method: [] for method in methods}
    near = {method: [] for method in methods}
    problems = []
    for problem, seed in sorted(cells):
        cell = cells[(problem, seed)]
        problems.append(problem)
        finite = {
            method: float(row["best"]) for method, row in cell.items() if valid(row)
        }
        if not finite:
            for method in methods:
                win[method].append(0)
                near[method].append(0)
            continue
        best = min(finite.values())
        starts = {
            float(row["initial"])
            for row in cell.values()
            if math.isfinite(float(row["initial"]))
        }
        if len(starts) != 1:
            raise ValueError(
                f"problem-seed cell has inconsistent starting objectives: {starts}"
            )
        initial = starts.pop()
        if best > initial + WIN_ATOL + WIN_RTOL * abs(initial):
            raise ValueError("best observed value is worse than the retained start")
        target = best + DM_TAU * (initial - best)
        for method in methods:
            value = finite.get(method)
            win[method].append(
                int(
                    value is not None
                    and value <= best + WIN_ATOL + WIN_RTOL * abs(best)
                )
            )
            near[method].append(int(value is not None and value <= target))
    return win, near, problems


def cluster_bootstrap_draws(values, problems, rng, samples):
    if len(values) != len(problems) or not values:
        raise ValueError(
            "bootstrap values and problem labels must be nonempty and aligned"
        )
    grouped = defaultdict(list)
    for problem, value in zip(problems, values, strict=True):
        grouped[problem].append(float(value))
    cluster_means = np.asarray(
        [np.mean(grouped[problem]) for problem in sorted(grouped)], dtype=float
    )
    indices = rng.integers(0, len(cluster_means), size=(samples, len(cluster_means)))
    return cluster_means[indices].mean(axis=1) * 100.0


def interval(values, problems, rng, samples):
    draws = cluster_bootstrap_draws(values, problems, rng, samples)
    return np.quantile(draws, [0.025, 0.975])


def latex_table(rows):
    """Render the validated campaign summary as an acmart table."""

    lines = [
        r"\begin{table*}[t]",
        r"\caption{Frozen CUTEst campaign. Intervals use paired problem-cluster bootstrap resampling; percentages retain unsuccessful cells as non-wins.}",
        r"\label{tbl:sota}",
        r"\centering",
        r"\small",
        r"\begin{tabular}{@{}lrrrrrr@{}}",
        r"\toprule",
        r"Method & Wins & Win \% [95\% CI] & Mean rank & Near-best \% [95\% CI] & Median work & Failures \\",
        r"\midrule",
    ]
    for row in rows:
        method = str(row["method"]).replace("_", r"\_")
        lines.append(
            f"{method} & {row['wins']} & {row['win_pct']:.1f} "
            f"[{row['win_ci_low']:.1f}, {row['win_ci_high']:.1f}] & "
            f"{row['mean_rank']:.2f} & {row['near_best_pct']:.1f} "
            f"[{row['near_ci_low']:.1f}, {row['near_ci_high']:.1f}] & "
            f"{row['median_work']:.0f} & {row['failures']} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--out-csv", required=True, type=Path)
    parser.add_argument("--out-org", required=True, type=Path)
    parser.add_argument("--out-tex", required=True, type=Path)
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20260710)
    args = parser.parse_args()

    with args.input.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("SOTA input contains no solver cells")
    methods = sorted({row["method"] for row in rows})
    summary = summarize_rows(rows)
    penalized_ranks = failure_aware_mean_ranks(rows)
    wins, near, problems = paired_indicators(rows, methods)
    n_cells = len(problems)
    if n_cells == 0:
        raise ValueError("SOTA input contains no problem-seed cells")
    work = defaultdict(list)
    failures = defaultdict(int)
    for row in rows:
        work[row["method"]].append(int(row["evals"]))
        if not valid(row):
            failures[row["method"]] += 1

    rng = np.random.default_rng(args.seed)
    output = []
    for method in methods:
        win_low, win_high = interval(
            wins[method], problems, rng, args.bootstrap_samples
        )
        near_low, near_high = interval(
            near[method], problems, rng, args.bootstrap_samples
        )
        metrics = summary.get(method, {})
        output.append(
            {
                "method": method,
                "wins": metrics.get("wins", 0),
                "win_pct": 100.0 * sum(wins[method]) / n_cells,
                "win_ci_low": win_low,
                "win_ci_high": win_high,
                "mean_rank": penalized_ranks[method],
                "near_best_pct": 100.0 * sum(near[method]) / n_cells,
                "near_ci_low": near_low,
                "near_ci_high": near_high,
                "median_work": float(np.median(work[method])),
                "failures": failures[method],
            }
        )
    output.sort(key=lambda row: (-row["wins"], row["mean_rank"]))

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.out_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)

    lines = [
        "#+CAPTION: Frozen CUTEst campaign. Intervals use paired problem-cluster bootstrap resampling; percentages include failed cells as non-wins.",
        "| Method | Wins | Win % [95% CI] | Mean rank | Near-best % [95% CI] | Median work | Failures |",
        "|-",
    ]
    for row in output:
        lines.append(
            f"| {row['method']} | {row['wins']} | {row['win_pct']:.1f} "
            f"[{row['win_ci_low']:.1f}, {row['win_ci_high']:.1f}] | "
            f"{row['mean_rank']:.2f} | {row['near_best_pct']:.1f} "
            f"[{row['near_ci_low']:.1f}, {row['near_ci_high']:.1f}] | "
            f"{row['median_work']:.0f} | {row['failures']} |"
        )
    args.out_org.write_text("\n".join(lines) + "\n")
    args.out_tex.write_text(latex_table(output), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
