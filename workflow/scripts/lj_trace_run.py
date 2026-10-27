"""One traced LJ38 seed, checked against the same binary with the sink off."""

from __future__ import annotations

import argparse
import csv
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


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(binary: Path, n: int, preset: str, seed: int, budget: int, mode: str, csv_path: Path) -> str:
    env = os.environ.copy()
    for key in THREAD_KEYS:
        env[key] = "1"
    completed = subprocess.run(
        [str(binary), str(n), preset, str(seed), str(budget), mode, str(csv_path)],
        check=False,
        capture_output=True,
        env=env,
        text=True,
    )
    if completed.returncode != 0:
        raise SystemExit(
            f"lj_trace {mode} exited {completed.returncode}: {completed.stderr.strip()}"
        )
    line = completed.stdout.strip().splitlines()
    if len(line) != 1:
        raise SystemExit(f"lj_trace {mode} returned {len(line)} lines, expected 1")
    return line[0]


def _field(line: str, key: str) -> str:
    for part in line.split():
        if part.startswith(key + "="):
            return part.split("=", 1)[1]
    raise SystemExit(f"lj_trace summary is missing {key}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--preset", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--patch", type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve()
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    quiet_csv = args.raw_dir / "quiet.csv"
    trace_csv = args.raw_dir / "events.csv"
    quiet = _run(binary, args.n, args.preset, args.seed, args.budget, "quiet", quiet_csv)
    traced = _run(binary, args.n, args.preset, args.seed, args.budget, "trace", trace_csv)
    (args.raw_dir / "quiet.txt").write_text(quiet + "\n", encoding="utf-8")
    (args.raw_dir / "trace.txt").write_text(traced + "\n", encoding="utf-8")
    quiet_bits = _field(quiet, "best_bits")
    trace_bits = _field(traced, "best_bits")
    quiet_calls = _field(quiet, "calls_to_hit")
    trace_calls = _field(traced, "calls_to_hit")
    if quiet_bits != trace_bits or quiet_calls != trace_calls:
        print(
            f"bug lj_trace {args.preset} seed {args.seed} "
            f"best_bits quiet={quiet_bits} trace={trace_bits} "
            f"calls_to_hit quiet={quiet_calls} trace={trace_calls}",
            flush=True,
        )
        raise SystemExit("traced and quiet runs disagree")
    rows = list(csv.DictReader(trace_csv.open(encoding="utf-8")))
    expected = {
        "force_calls",
        "current_energy",
        "best_energy",
        "event_type",
        "arm",
        "temperature",
    }
    if not rows or set(rows[0]) != expected:
        raise SystemExit(f"trace CSV columns are {sorted(rows[0]) if rows else []}")
    kinds = {row["event_type"] for row in rows}
    allowed = {
        "accept",
        "reject",
        "bank_insert",
        "bank_draw",
        "retire",
        "arm_switch",
        "temperature_update",
    }
    unknown = kinds - allowed
    if unknown:
        raise SystemExit(f"unknown event_type {sorted(unknown)}")
    sealed_csv = args.small_dir / "events.csv"
    args.small_dir.mkdir(parents=True, exist_ok=True)
    sealed_csv.write_bytes(trace_csv.read_bytes())
    proof = {
        "best": _field(traced, "best"),
        "best_bits": trace_bits,
        "calls_to_hit": trace_calls,
        "charged": int(_field(traced, "charged")),
        "events": len(rows),
        "hit": int(_field(traced, "hit")),
        "launched": True,
        "n": args.n,
        "preset": args.preset,
        "quiet_best_bits": quiet_bits,
        "quiet_calls_to_hit": quiet_calls,
        "seed": args.seed,
        "status": "produced-by-rule",
        "trace_matches_quiet": True,
    }
    (args.small_dir / "proof.json").write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    status = {
        **proof,
        "anneal_patch_sha256": _sha256_file(args.patch),
        "binary_sha256": _sha256_file(binary),
        "budget": args.budget,
        "measurement": True,
    }
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=args.seed,
        budget=args.budget,
        system=f"lj{args.n}",
        method="lj_trace",
        mechanism=args.preset,
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    (args.small_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    seal(args.small_dir, args.raw_dir, args.archive, fields)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
