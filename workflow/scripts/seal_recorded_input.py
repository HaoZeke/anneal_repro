"""Seal complete handoff inputs and record fail-closed remainders.

Checksums come from resources/anneal-repro-inputs/SHA256SUMS. Two listed
files are deliberately absent: the paper-input stub bundle, whose rule
names are implemented here, and equal_wall.py, which embeds a workspace
path and a store path.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

from workflow.scripts.seal_job import job_fields, seal

ROOT = Path("resources/anneal-repro-inputs")
EXCLUDED = {
    "gofee-equal-wall/equal_wall.py": (
        "not vendored: the campaign script embeds a workspace path and a store path"
    ),
    "paper-input-stubs.bundle": (
        "reviewed at 97eec31 and not vendored; the rule names are real rules"
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_tree() -> dict[str, str]:
    """Check every listed file. Excluded names must be absent and hashed in the sums."""
    sums = ROOT / "SHA256SUMS"
    if not sums.is_file():
        raise SystemExit(f"missing {sums}")
    seen: dict[str, str] = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, relative = line.split(None, 1)
        relative = relative.strip()
        seen[relative] = digest
        path = ROOT / relative
        if relative in EXCLUDED:
            if path.exists():
                raise SystemExit(f"excluded file is present: {relative}")
            continue
        if not path.is_file():
            raise SystemExit(f"missing handoff file: {relative}")
        got = _sha256(path)
        if got != digest:
            raise SystemExit(f"sha256 mismatch for {relative}")
    missing = sorted(set(EXCLUDED) - set(seen))
    if missing:
        raise SystemExit(f"excluded files are not in SHA256SUMS: {missing}")
    return seen


def _load(relative: str) -> dict:
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def _status_for(kind: str, sums: dict[str, str]) -> tuple[str, str, int, dict]:
    if kind == "entropy":
        document = _load("entropy-T/repro.yaml")
        payload = {
            "cpu_model_id": "207",
            "current_law": document["current_law"],
            "dropped_law": document["dropped_law"],
            "launched": False,
            "measurement": False,
            "note": "Per-seed CSVs are sealed from the handoff. The searches were not rerun.",
            "rows_checked": document["rows_checked"],
            "status": "verified-from-handoff",
            "v1_binary_present": bool(document["v1"]["binary_present"]),
            "v1_tip": document["v1"]["tip"],
            "v2_binary_present": bool(document["v2"]["binary_present"]),
            "v2_tip": document["v2"]["tip"],
        }
        return "entropy-T", "entropy_t_per_seed", 0, payload
    if kind == "reference":
        document = _load("reference-minima/repro.yaml")
        results = json.loads((ROOT / "reference-minima/results.json").read_text(encoding="utf-8"))
        logs = results["logs"]
        payload = {
            "au38_relaxed_eV": logs["sc"]["au_38_relaxed_energy"],
            "au75_relaxed_eV": logs["sc"]["au_75_relaxed_energy"],
            "binaries": {
                "sc_minima": sums["reference-minima/binaries/sc_minima"],
                "sw_minima": sums["reference-minima/binaries/sw_minima"],
                "tersoff_minima": sums["reference-minima/binaries/tersoff_minima"],
            },
            "c_minimum_eV": logs["tersoff"]["c_minimum_energy_eV"],
            "launched": False,
            "measurement": False,
            "note": (
                "Metal references are these measured energies. "
                "metal_cell stays fail-closed because its search binary is empty."
            ),
            "pt38_relaxed_eV": logs["sc"]["pt_38_relaxed_energy"],
            "pt75_relaxed_eV": logs["sc"]["pt_75_relaxed_energy"],
            "si_sw_diamond_eV": logs["sw"]["diamond_energy_eV"],
            "si_tersoff_eV": logs["tersoff"]["si_minimum_energy_eV"],
            "status": "verified-from-handoff",
        }
        if document.get("status") != "complete":
            raise SystemExit("reference-minima is not complete")
        return "reference-minima", "reference_minima", 0, payload
    if kind == "lj150":
        document = _load("lj150-budget/repro.yaml")
        payload = {
            "cpu_model_id": "207",
            "force_call_budget": document["force_call_budget"],
            "launched": False,
            "measurement": False,
            "note": (
                "Partial rows are sealed. wall_seconds is elapsed time, not a cap. "
                "The cell is not launched."
            ),
            "provenance_of_rows": "verified-from-handoff",
            "status": "absent",
            "wall_cap": "absent",
        }
        return "lj150-budget", "lj150_budget", 0, payload
    if kind == "gofee":
        document = _load("gofee-equal-wall/repro.yaml")
        hardware = json.loads(
            (ROOT / "gofee-equal-wall/hardware.json").read_text(encoding="utf-8")
        )
        payload = {
            "cpu_model_id": hardware["model"],
            "equal_wall_py": "not_vendored",
            "equal_wall_py_sha256": sums["gofee-equal-wall/equal_wall.py"],
            "launched": False,
            "measurement": False,
            "must_not_mix_cpu_models": bool(document["must_not_mix_cpu_models"]),
            "note": EXCLUDED["gofee-equal-wall/equal_wall.py"],
            "single_cpu_model": True,
            "status": "absent",
            "wall_cap": "absent",
        }
        if hardware["model"] != "207":
            raise SystemExit("gofee hardware is not the single recorded CPU model 207")
        return "gofee-equal-wall", "gofee_equal_wall_cost_shares", 0, payload
    raise SystemExit(f"unknown kind {kind}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("entropy", "reference", "lj150", "gofee"))
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    args = parser.parse_args()
    sums = verify_tree()
    system, method, budget, payload = _status_for(args.kind, sums)
    args.small_dir.mkdir(parents=True, exist_ok=True)
    (args.small_dir / "status.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=0,
        budget=budget,
        system=system,
        method=method,
        mechanism="recorded-input",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(args.small_dir, None, None, fields)
    return 0


if __name__ == "__main__":
    sys.exit(main())
