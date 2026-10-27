"""One entropy-temperature seed on the library stream."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from workflow.scripts.seal_job import job_fields, seal

THREAD_KEYS = (
    "RAYON_NUM_THREADS",
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)
ROW_COLUMNS = (
    "n",
    "seed",
    "budget",
    "reference",
    "tol",
    "config",
    "occupancy_temperature",
    "config_digest",
    "charged",
    "best",
    "hit",
    "force_to_hit",
    "wall_seconds",
    "hops",
    "temp_min",
    "temp_max",
    "temp_mean",
    "temp_count",
    "raised",
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, float):
        return format(value, ".17g")
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--preset", required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--tol", required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--patch", type=Path, required=True)
    args = parser.parse_args()
    if args.arm not in {"fixed", "entropy"}:
        raise SystemExit(f"arm must be fixed or entropy, got {args.arm}")
    binary = args.binary.resolve()
    env = os.environ.copy()
    for key in THREAD_KEYS:
        env[key] = "1"
    completed = subprocess.run(
        [
            str(binary),
            str(args.n),
            str(args.seed),
            str(args.budget),
            args.reference,
            args.tol,
            args.preset,
            args.arm,
        ],
        check=False,
        capture_output=True,
        env=env,
        text=True,
    )
    if completed.returncode != 0:
        raise SystemExit(f"ljrunner exited {completed.returncode}: {completed.stderr.strip()}")
    lines = completed.stdout.strip().splitlines()
    if len(lines) != 1:
        raise SystemExit(f"ljrunner returned {len(lines)} lines, expected 1")
    payload = json.loads(lines[0])
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    (args.raw_dir / "ljrunner.json").write_text(lines[0] + "\n", encoding="utf-8")
    args.small_dir.mkdir(parents=True, exist_ok=True)
    header = ",".join(ROW_COLUMNS)
    values = ",".join(_cell(payload.get(column)) for column in ROW_COLUMNS)
    (args.small_dir / "row.csv").write_text(header + "\n" + values + "\n", encoding="utf-8")
    hit = bool(payload["hit"])
    status = {
        "arm": args.arm,
        "best": payload["best"],
        "best_bits": payload["best_bits"],
        "binary_sha256": _sha256_file(binary),
        "budget": args.budget,
        "charged": payload["charged"],
        "config_digest": payload["config_digest"],
        "force_to_hit": payload["force_to_hit"],
        "hit": hit,
        "hops": payload["hops"],
        "launched": True,
        "measurement": True,
        "n": args.n,
        "occupancy_temperature": payload["occupancy_temperature"],
        "preset": args.preset,
        "raised": payload["raised"],
        "reference": payload["reference"],
        "seed": args.seed,
        "status": "produced-by-rule",
        "temp_count": payload["temp_count"],
        "temp_max": payload["temp_max"],
        "temp_mean": payload["temp_mean"],
        "temp_min": payload["temp_min"],
        "tol": payload["tol"],
        "anneal_patch_sha256": _sha256_file(args.patch),
    }
    (args.small_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=args.seed,
        budget=args.budget,
        system=f"lj{args.n}",
        method="entropy_t",
        mechanism=f"{args.preset}-{args.arm}",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(args.small_dir, args.raw_dir, args.archive, fields)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
