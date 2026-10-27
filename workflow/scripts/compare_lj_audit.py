"""Compare lj_cell seals to the da7f9422 audit, seed for seed.

Boards whose audit summary lists no scientific mismatches use the sealed
reference CSV as the audit row. Where the summary lists mismatches, the
audit value is the recorded "ours" field. A difference is a bug. This
script exits 2 and prints every one.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from workflow.lj_csm.score import call_par2
from workflow.scripts.vendor_pin import commit_from_gitrepo

SYSTEMS = ("lj38", "lj55", "lj75", "lj98")
ARMS = ("derived", "recommended")
FIELDS = ("best", "hit", "force_count", "force_to_hit")
REF_KEY = "saddle"  # field name in sealed summaries


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _expected(reference_csv: Path, summary: dict) -> dict[str, dict[str, str]]:
    rows = {row["seed"]: dict(row) for row in _rows(reference_csv)}
    for item in summary[REF_KEY].get("scientific_mismatches") or []:
        seed = str(item["seed"])
        field = item["field"]
        if seed not in rows or field not in FIELDS:
            continue
        rows[seed][field] = str(item["ours"])
    return rows


def _rule_rows(root: Path, system: str, arm: str) -> dict[str, dict]:
    found = {}
    directory = root / system / arm
    if not directory.is_dir():
        return found
    for status_path in sorted(directory.glob("seed-*/status.json")):
        status = json.loads(status_path.read_text(encoding="utf-8"))
        found[str(status["seed"])] = status
    return found


def _charged(calls_to_hit: int | None) -> float | None:
    return None if calls_to_hit is None else float(calls_to_hit)


def compare(results: Path, audit: Path, reference_dir: Path) -> dict:
    bugs = []
    boards = []
    for system in SYSTEMS:
        for arm in ARMS:
            name = f"{system}-{arm}"
            summary = json.loads((audit / name / "summary.json").read_text(encoding="utf-8"))
            expected = _expected(
                reference_dir / f"{name}-seeds-{summary['first']}-{summary['last']}.csv",
                summary,
            )
            got = _rule_rows(results, system, arm)
            missing = sorted(set(expected) - set(got), key=int)
            for seed in missing:
                bugs.append({"board": name, "seed": seed, "field": "seed", "audit": seed, "rule": ""})
            charged: list[float | None] = []
            for seed in sorted(expected, key=int):
                if seed not in got:
                    charged.append(None)
                    continue
                status = got[seed]
                rule_hit = "1" if status["hit"] else "0"
                rule_calls = "" if status["calls_to_hit"] is None else str(status["calls_to_hit"])
                rule_force = "" if status.get("force_count") is None else str(status["force_count"])
                actual = {
                    "best": status["best_energy"],
                    "hit": rule_hit,
                    "force_count": rule_force,
                    "force_to_hit": rule_calls,
                }
                for field in FIELDS:
                    if actual[field] != expected[seed][field]:
                        bugs.append(
                            {
                                "board": name,
                                "seed": seed,
                                "field": field,
                                "audit": expected[seed][field],
                                "rule": actual[field],
                            }
                        )
                charged.append(_charged(status["calls_to_hit"]))
            budget = int(summary["budget"])
            par2 = call_par2(charged, budget) if charged and not missing else None
            audit_par2 = float(summary["call_par2"])
            if par2 is None or abs(par2 - audit_par2) > 1e-6:
                bugs.append(
                    {
                        "board": name,
                        "seed": "*",
                        "field": "call_par2",
                        "audit": audit_par2,
                        "rule": par2,
                    }
                )
            hits = sum(status["hit"] for status in got.values())
            boards.append(
                {
                    "name": name,
                    "audit_hits": summary["hits"],
                    "audit_n": summary["n_seeds"],
                    "audit_call_par2": audit_par2,
                    "rule_hits": hits,
                    "rule_n": len(got),
                    "rule_call_par2": par2,
                }
            )
    return {"boards": boards, "bugs": bugs}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=Path("results/lj"))
    parser.add_argument("--audit", type=Path, default=Path("results_lj_csm"))
    parser.add_argument(
        "--saddle",
        type=Path,
        default=Path("campaign_sources/saddle-da7f9422"),
    )
    parser.add_argument("--report", type=Path, default=Path("resources/lj-produced/board.json"))
    args = parser.parse_args()
    report = compare(args.results, args.audit, args.saddle)
    pin = commit_from_gitrepo(Path("anneal/.gitrepo").read_text(encoding="utf-8"))
    report["anneal_commit"] = pin
    report["anneal_pin_source"] = "anneal/.gitrepo"
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    provenance = args.report.parent / "PROVENANCE"
    provenance.write_text(
        f"anneal_commit={pin}\n"
        "anneal_pin_source=anneal/.gitrepo\n"
        f"bugs={len(report['bugs'])}\n",
        encoding="utf-8",
    )
    for bug in report["bugs"]:
        print(
            f"bug {bug['board']} seed {bug['seed']} {bug['field']}: "
            f"audit {bug['audit']} rule {bug['rule']}",
            file=sys.stderr,
        )
    if report["bugs"]:
        print(f"{len(report['bugs'])} mismatches", file=sys.stderr)
        return 2
    for board in report["boards"]:
        print(
            f"{board['name']} hits {board['rule_hits']}/{board['rule_n']} "
            f"call_par2 {board['rule_call_par2']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
