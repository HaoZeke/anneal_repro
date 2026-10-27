"""Compare the 66f64a69 paper_controls campaign with the reference run's lj/ logs.

A hit's force_to_hit is the charged count on the first improvements row
at or below the reference plus 0.001. The median is statistics.median of
those counts. PAR-2 charges twice the budget on a miss. The GMIN figure
is the OptBench call PAR-2 58029.630. Under half means the anneal PAR-2
is below half of that number.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "resources" / "anneal-hit-scoring-v1" / "lj"
BLOCKS = (
    ("lj38", "recommended", 72, 400_000),
    ("lj38", "derived", 72, 400_000),
    ("lj75", "recommended", 48, 4_000_000),
    ("lj75", "derived", 48, 4_000_000),
)
# OptBench wales-27058, produced-by-rule on this port. The later Wales svn
# tree on this host is the second number. Neither is a v12 log.
GMIN_CALL_PAR2 = Decimal("58029.630")
GMIN_SVN_CALL_PAR2 = Decimal("80459.495")
GMIN_BINARY = "ea3b030cb10381bb9092f1fbc6310b469ddcae982f7a9eed87380b137915fdd4"


def parse_control_log(text: str) -> tuple[dict[str, str], list[dict]]:
    header: dict[str, str] = {}
    seeds: list[dict] = []
    current: dict | None = None
    for line in text.splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        if key == "seed":
            if current is not None:
                seeds.append(_finish(current))
            current = {"seed": int(value)}
            continue
        if current is None:
            header[key] = value
        else:
            current[key] = value
    if current is not None:
        seeds.append(_finish(current))
    return header, seeds


def _finish(raw: dict) -> dict:
    force_to_hit = raw.get("force_to_hit", "-")
    hit = raw.get("hit") == "true"
    return {
        "best": raw.get("best", ""),
        "force_count": int(raw["force_count"]),
        "force_to_hit": None if force_to_hit == "-" else int(force_to_hit),
        "generations": int(raw.get("generations", "0")),
        "hit": hit,
        "seed": int(raw["seed"]),
        "wall_seconds": raw.get("wall_seconds", ""),
    }


def block_stats(rows: list[dict], budget: int) -> dict:
    hits = [row for row in rows if row["hit"]]
    if any(row["hit"] and row["force_to_hit"] is None for row in rows):
        raise SystemExit("a hit is missing force_to_hit")
    if any((not row["hit"]) and row["force_to_hit"] is not None for row in rows):
        raise SystemExit("a miss carries force_to_hit")
    median = None
    if hits:
        median = statistics.median(row["force_to_hit"] for row in hits)
    total = 0
    for row in rows:
        total += row["force_to_hit"] if row["hit"] else 2 * budget
    par2 = Fraction(total, len(rows)) if rows else None
    return {
        "hits": len(hits),
        "median_force_to_hit": median,
        "n": len(rows),
        "par2": float(par2) if par2 is not None else None,
        "par2_exact": str(par2) if par2 is not None else None,
    }


def differing_seeds(ours: list[dict], reference: list[dict]) -> list[dict]:
    by_seed = {row["seed"]: row for row in reference}
    diffs = []
    for row in ours:
        other = by_seed.get(row["seed"])
        if other is None:
            diffs.append({"seed": row["seed"], "reason": "missing from reference"})
            continue
        fields = []
        for key in ("best", "force_count", "force_to_hit", "hit"):
            if row[key] != other[key]:
                fields.append({"field": key, "ours": row[key], "reference": other[key]})
        if fields:
            diffs.append({"fields": fields, "seed": row["seed"]})
    return diffs


def gmin_ratio(par2_exact: str | None) -> dict | None:
    if par2_exact is None:
        return None
    value = Fraction(par2_exact)
    gmin = Fraction(GMIN_CALL_PAR2)
    svn = Fraction(GMIN_SVN_CALL_PAR2)
    ratio = Decimal(value.numerator) / Decimal(value.denominator) / GMIN_CALL_PAR2
    return {
        "anneal_par2_exact": par2_exact,
        "gmin_binary_sha256": GMIN_BINARY,
        "gmin_call_par2": str(GMIN_CALL_PAR2),
        "gmin_svn_call_par2": str(GMIN_SVN_CALL_PAR2),
        "ratio_to_optbench": format(ratio, "f"),
        "under_half_of_optbench": value * 2 < gmin,
        "under_half_of_svn": value * 2 < svn,
    }


def _load_status(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "best": payload["best"],
        "force_count": int(payload["force_count"]),
        "force_to_hit": payload["force_to_hit"],
        "hit": bool(payload["hit"]),
        "seed": int(payload["seed"]),
    }


def summarise(root: Path, reference_dir: Path) -> dict:
    blocks = []
    for system, preset, count, budget in BLOCKS:
        rows = []
        for seed in range(2000, 2000 + count):
            path = root / system / preset / f"seed-{seed}" / "status.json"
            if not path.is_file():
                raise SystemExit(f"missing {path}")
            rows.append(_load_status(path))
        rows.sort(key=lambda item: item["seed"])
        log_name = f"{system}-{preset}.txt"
        _header, reference_rows = parse_control_log(
            (reference_dir / log_name).read_text(encoding="utf-8")
        )
        reference_rows = [row for row in reference_rows if 2000 <= row["seed"] < 2000 + count]
        stats = block_stats(rows, budget)
        reference_stats = block_stats(reference_rows, budget)
        diffs = differing_seeds(rows, reference_rows)
        blocks.append(
            {
                "budget": budget,
                "diffs": diffs,
                "ours": stats,
                "preset": preset,
                "reference": reference_stats,
                "reference_log": log_name,
                "system": system,
            }
        )
    derived = next(block for block in blocks if block["system"] == "lj75" and block["preset"] == "derived")
    recommended = next(
        block for block in blocks if block["system"] == "lj75" and block["preset"] == "recommended"
    )
    return {
        "blocks": blocks,
        "gmin": {
            "derived": gmin_ratio(derived["ours"]["par2_exact"]),
            "headline": (
                "The previous headline used the 200-seed lj_cell derived PAR-2 "
                "27107.045. This ratio uses the 48-seed 66f64a69 paper_controls block."
            ),
            "recommended": gmin_ratio(recommended["ours"]["par2_exact"]),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    args = parser.parse_args(argv)
    payload = summarise(args.root, args.reference)
    hardware, digest = shared_hardware_payload()
    payload["hardware_sha256"] = digest
    payload["driver"] = "paper_controls"
    payload["anneal_commit"] = "66f64a691a77335bc89ff20a100f3c010257855f"
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.hardware.write_text(hardware, encoding="utf-8")
    for block in payload["blocks"]:
        ours = block["ours"]
        print(
            f"{block['system']} {block['preset']} {ours['hits']}/{ours['n']} "
            f"median {ours['median_force_to_hit']} diffs {len(block['diffs'])}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
