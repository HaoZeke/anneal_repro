"""McNemar and Newcombe for the 66f64a69 water arms against the sealed CREST runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.water_independent_summary import _hit_contrast

ROOT = Path(__file__).resolve().parents[2]
COUNT = 96
BUDGET = 4000
GATE = "0.784112"


def _rows(directory: Path) -> list[dict]:
    rows = []
    for seed in range(COUNT):
        path = directory / f"seed-{seed:04d}.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        if row.get("isomer_gate_A") != GATE:
            raise SystemExit(f"{path} gate {row.get('isomer_gate_A')}")
        if int(row["force_count"]) > BUDGET and row["arm"] != "probe":
            raise SystemExit(f"{path} spent {row['force_count']}")
        rows.append(row)
    return rows


def _crest(directory: Path) -> list[dict]:
    rows = []
    for seed in range(COUNT):
        path = directory / f"ensemble-{seed:04d}" / "status.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        if int(row["seed"]) != seed:
            raise SystemExit(f"crest seed {row['seed']}")
        rows.append(row)
    return rows


def _sealed_default_diffs(rows: list[dict], sealed: Path) -> list[int]:
    diffs = []
    if not sealed.is_dir():
        return diffs
    for row in rows:
        path = sealed / f"ensemble-{row['seed']:04d}" / "status.json"
        if not path.is_file():
            continue
        previous = json.loads(path.read_text(encoding="utf-8"))
        if bool(previous["hit"]) != bool(row["hit"]) or previous.get("best_energy") != row["best_energy"]:
            diffs.append(int(row["seed"]))
    return diffs


def summarise(root: Path, crest_dir: Path, sealed_default: Path) -> dict:
    default = _rows(root / "default")
    fair = _rows(root / "fair")
    crest = _crest(crest_dir)
    return {
        "anneal_commit": "66f64a691a77335bc89ff20a100f3c010257855f",
        "budget": BUDGET,
        "crest_hits": sum(1 for row in crest if row["hit"]),
        "default": {
            "contrast": _hit_contrast(
                default, crest, first_arm="default", second_arm="CREST"
            ),
            "hits": sum(1 for row in default if row["hit"]),
            "sealed_sample_diffs": _sealed_default_diffs(default, sealed_default),
        },
        "fair": {
            "contrast": _hit_contrast(fair, crest, first_arm="fair", second_arm="CREST"),
            "hits": sum(1 for row in fair if row["hit"]),
            "max_force_count": max(int(row["force_count"]) for row in fair),
        },
        "isomer_gate_A": GATE,
        "n": COUNT,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--crest", type=Path, required=True)
    parser.add_argument("--sealed-default", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    args = parser.parse_args(argv)
    payload = summarise(args.root, args.crest, args.sealed_default)
    hardware, digest = shared_hardware_payload()
    payload["hardware_sha256"] = digest
    args.summary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.hardware.write_text(hardware, encoding="utf-8")
    for arm in ("default", "fair"):
        contrast = payload[arm]["contrast"]
        print(
            f"{arm} {payload[arm]['hits']}/96 "
            f"mcnemar {contrast['mcnemar_exact_p']} "
            f"newcombe {contrast['newcombe_95']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
