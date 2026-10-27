"""Compare sealed lj_cell rows with the v5 handoff CSVs.

A row mismatches when the printed best energy, the charged call count, or
the hit flag differs. v5 force_count is the early-stop ledger from lj_gate.
lj_cluster_search charges the full budget, so call mismatches are expected
when the energies still agree.
"""

from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path


PAIRS = (
    ("lj38", "recommended", "resources/campaigns/lj-v5/lj38-recommended-seeds-2000-2071.csv"),
    ("lj38", "derived", "resources/campaigns/lj-v5/lj38-derived-seeds-2000-2071.csv"),
    ("lj55", "recommended", "resources/campaigns/lj-v5/lj55-recommended-seeds-2000-2047.csv"),
    ("lj55", "derived", "resources/campaigns/lj-v5/lj55-derived-seeds-2000-2047.csv"),
    ("lj75", "recommended", "resources/campaigns/lj-v5/lj75-recommended-seeds-2000-2199.csv"),
    ("lj75", "derived", "resources/campaigns/lj-v5/lj75-derived-seeds-2000-2199.csv"),
    ("lj98", "recommended", "resources/campaigns/lj-v5/lj98-recommended-seeds-2000-2047.csv"),
    ("lj98", "derived", "resources/campaigns/lj-v5/lj98-derived-seeds-2000-2047.csv"),
)


def _board_row(status: dict) -> dict:
    return {
        "calls": status["calls"],
        "calls_to_hit": status.get("calls_to_hit"),
        "energy": status["best_energy"],
        "hit": int(bool(status["hit"])),
        "preset": status["preset"],
        "seed": status["seed"],
        "status": status["status"],
        "system": status["system"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=Path("results/lj"))
    parser.add_argument("--out", type=Path, default=Path("resources/lj-produced/board.json"))
    args = parser.parse_args()
    rows = []
    mismatches = []
    missing = []
    for system, preset, csv_path in PAIRS:
        with Path(csv_path).open(encoding="utf-8", newline="") as handle:
            reference_rows = list(csv.DictReader(handle))
        for reference in reference_rows:
            seed = reference["seed"]
            status_path = args.results / system / preset / f"seed-{seed}" / "status.json"
            if not status_path.is_file():
                missing.append({"preset": preset, "seed": int(seed), "system": system})
                continue
            status = json.loads(status_path.read_text(encoding="utf-8"))
            if status.get("status") != "produced-by-rule" or not status.get("measurement"):
                missing.append({"preset": preset, "seed": int(seed), "system": system})
                continue
            rows.append(_board_row(status))
            energy_ok = Decimal(status["best_energy"]) == Decimal(reference["best"])
            calls_ok = int(status["calls"]) == int(reference["force_count"])
            hit_ok = int(bool(status["hit"])) == int(reference["hit"])
            if energy_ok and calls_ok and hit_ok:
                continue
            mismatches.append(
                {
                    "calls_rule": int(status["calls"]),
                    "calls_to_hit_rule": status.get("calls_to_hit"),
                    "calls_v5": int(reference["force_count"]),
                    "energy_rule": status["best_energy"],
                    "energy_v5": reference["best"],
                    "force_to_hit_v5": reference["force_to_hit"],
                    "hit_rule": int(bool(status["hit"])),
                    "hit_v5": int(reference["hit"]),
                    "preset": preset,
                    "seed": int(seed),
                    "system": system,
                }
            )
    payload = {
        "compared": len(rows),
        "energy_mismatches": sum(
            Decimal(item["energy_rule"]) != Decimal(item["energy_v5"]) for item in mismatches
        ),
        "hit_mismatches": sum(item["hit_rule"] != item["hit_v5"] for item in mismatches),
        "call_mismatches": sum(item["calls_rule"] != item["calls_v5"] for item in mismatches),
        "mismatches": mismatches,
        "missing": missing,
        "rows": rows,
        "status": "produced-by-rule" if rows and not missing else "absent",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"compared {payload['compared']} missing {len(missing)} "
        f"energy {payload['energy_mismatches']} calls {payload['call_mismatches']} "
        f"hit {payload['hit_mismatches']}"
    )
    return 0 if not missing else 2


if __name__ == "__main__":
    raise SystemExit(main())
