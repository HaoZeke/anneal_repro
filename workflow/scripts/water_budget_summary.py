"""Call account and paired hit tests for the budgeted water polish.

Question 1 uses the replay. Search calls are 4000. Polish calls are the
LBFGS calls, the parsed ``crest --opt extreme`` calls, and the geometry
reevaluation. A total above 4000 is the uncharged post-step.

(a) is the fair arm against the original CREST runs. The fair total is
the ledger after the reserve was put back, and it is at most 4000.
(b) is the recorded polish arm against CREST's best frame run through
the same polish. Both sides there are a 4000-call trajectory plus that
post-step.

The exact McNemar p-value and Newcombe's method 10 are the functions
the independent summary uses. The difference is the first arm minus the
second.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.water_independent_summary import (
    GATE,
    START,
    _hit_contrast,
    _round6,
    wilson,
)
from workflow.scripts.water_v7_summary import WILSON_Z

BUDGET = 4000
COUNT = 96


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(root: Path, arm: str) -> list[dict]:
    rows = []
    for seed in range(COUNT):
        path = root / arm / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed or row.get("arm") != arm:
            raise SystemExit(f"{path} is seed {row.get('seed')} arm {row.get('arm')}")
        if int(row["budget"]) != BUDGET:
            raise SystemExit(f"{path} budget is {row['budget']}")
        if row.get("window") != "independent":
            raise SystemExit(f"{path} window is {row.get('window')}")
        if not isinstance(row["hit"], bool):
            raise SystemExit(f"{path} hit is {row['hit']!r}")
        rows.append(row)
    return rows


def _call_row(seed: int, recorded: dict, fair: dict) -> dict:
    if recorded["external_polish"] == "inside":
        if fair.get("fair_source") != "recorded-inside":
            raise SystemExit(f"seed {seed} inside seal was rerun")
        search = BUDGET
        lbfgs = crest = reeval = 0
    else:
        if fair.get("fair_source") != "rerun":
            raise SystemExit(f"seed {seed} over-budget seal was not rerun")
        if int(fair["probe_force_calls"]) != int(recorded["force_count"]):
            raise SystemExit(f"seed {seed} replay force disagrees with the seal")
        if fair["probe_external_polish"] != recorded["external_polish"]:
            raise SystemExit(f"seed {seed} replay outcome disagrees with the seal")
        search = int(fair["probe_search_calls"])
        lbfgs = int(fair["probe_polish_lbfgs_calls"])
        crest = int(fair["probe_polish_crest_calls"])
        reeval = int(fair["probe_polish_reeval_calls"])
        if search != BUDGET:
            raise SystemExit(f"seed {seed} replay search is {search}")
        if lbfgs + reeval != int(recorded["force_count"]) - BUDGET:
            raise SystemExit(f"seed {seed} replay water polish disagrees with the seal")
    polish = lbfgs + crest + reeval
    total = search + polish
    return {
        "external_polish": recorded["external_polish"],
        "over_budget": total > BUDGET,
        "polish_calls": polish,
        "polish_crest_calls": crest,
        "polish_lbfgs_calls": lbfgs,
        "polish_reeval_calls": reeval,
        "search_calls": search,
        "seed": seed,
        "total_calls": total,
    }


def _arm_summary(
    rows: list[dict],
    other: list[dict],
    difference: str,
    *,
    first_arm: str,
    second_arm: str,
) -> dict:
    contrast = _hit_contrast(rows, other, first_arm=first_arm, second_arm=second_arm)
    contrast["difference"] = difference
    hits = sum(1 for row in rows if row["hit"])
    low, high = wilson(hits, COUNT, WILSON_Z)
    blocks = [
        sum(1 for row in rows[start : start + 32] if row["hit"])
        for start in (0, 32, 64)
    ]
    return {
        "blocks_of_32": blocks,
        "contrast": contrast,
        "hits": hits,
        "wilson_95": [low, high],
        "wilson_95_6": [_round6(low), _round6(high)],
    }


def summarize(root: Path) -> dict:
    recorded = _rows(root, "polish")
    crest = _rows(root, "crest")
    fair = _rows(root, "polish-fair")
    polished = _rows(root, "crest-polished")
    calls = [_call_row(seed, recorded[seed], fair[seed]) for seed in range(COUNT)]
    over = [row for row in calls if row["over_budget"]]
    fair_totals = []
    for row in fair:
        total = int(row["total_calls"])
        if total != int(row["search_calls"]) + int(row["polish_calls"]):
            raise SystemExit(f"fair seed {row['seed']} calls do not add up")
        if total > BUDGET or int(row["force_count"]) != total:
            raise SystemExit(f"fair seed {row['seed']} total {total} exceeds {BUDGET}")
        if row["start_sha256"] != START or row["isomer_gate_A"] != GATE:
            raise SystemExit(f"fair seed {row['seed']} start or gate diverged")
        fair_totals.append(total)
    crest_totals = []
    for row in polished:
        polish_calls = int(row["polish_calls"])
        total = int(row["total_calls"])
        if int(row["md_calls"]) != BUDGET or total != BUDGET + polish_calls:
            raise SystemExit(f"crest-polished seed {row['seed']} total is {total}")
        if int(row["search_calls"]) != 0 or int(row["polish_only"]) != 1:
            raise SystemExit(f"crest-polished seed {row['seed']} was not polish-only")
        parts = (
            int(row["polish_lbfgs_calls"])
            + int(row["polish_crest_calls"])
            + int(row["polish_reeval_calls"])
        )
        if parts != polish_calls:
            raise SystemExit(f"crest-polished seed {row['seed']} polish calls disagree")
        if row["start_sha256"] != START or row["isomer_gate_A"] != GATE:
            raise SystemExit(f"crest-polished seed {row['seed']} start or gate diverged")
        crest_totals.append(total)
    fair_report = _arm_summary(
        fair, crest, "fair polish minus CREST", first_arm="polish-fair", second_arm="CREST"
    )
    paired = _arm_summary(
        recorded,
        polished,
        "recorded polish minus polished CREST",
        first_arm="polish",
        second_arm="crest-polished",
    )
    polished_hits = sum(1 for row in polished if row["hit"])
    polished_low, polished_high = wilson(polished_hits, COUNT, WILSON_Z)
    return {
        "budget": BUDGET,
        "campaign": "independent",
        "charged_polish": {
            "arm": "polish-fair",
            "calls": "search plus LBFGS plus CREST energy+gradient plus reevaluation",
            "max_total_calls": max(fair_totals),
            "seeds_at_budget": sum(1 for total in fair_totals if total == BUDGET),
            "seeds_under_budget": sum(1 for total in fair_totals if total < BUDGET),
        },
        "crest_hits": sum(1 for row in crest if row["hit"]),
        "crest_polished": {
            "arm": "crest-polished",
            "hits": polished_hits,
            "max_total_calls": max(crest_totals),
            "md_calls": BUDGET,
            "min_total_calls": min(crest_totals),
            "post_step": "same uncharged polish as the recorded polish arm",
            "wilson_95_6": [_round6(polished_low), _round6(polished_high)],
        },
        "fair": fair_report,
        "n": COUNT,
        "paired_with_crest_post_step": paired,
        "recorded_polish_calls": {
            "max_total_calls": max(row["total_calls"] for row in calls),
            "rows": calls,
            "seeds_over_budget": len(over),
            "uncharged": (
                "LBFGS is granted after the search has spent 4000. "
                "CREST --opt extreme is not on the water ledger."
            ),
        },
        "recorded_polish_hits": sum(1 for row in recorded if row["hit"]),
        "role": "budget-check",
        "start_sha256": START,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    args = parser.parse_args()
    payload, digest = shared_hardware_payload()
    report = summarize(args.root)
    fair = _rows(args.root, "polish-fair")
    if {row["hardware_sha256"] for row in fair} != {digest}:
        raise SystemExit("fair hardware digest disagrees with this machine")
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    args.summary.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    view = {key: value for key, value in report.items() if key != "recorded_polish_calls"}
    view["recorded_polish_calls"] = {
        key: value
        for key, value in report["recorded_polish_calls"].items()
        if key != "rows"
    }
    print(json.dumps(view, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
