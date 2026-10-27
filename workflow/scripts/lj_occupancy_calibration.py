"""Regenerate the LJ38 census radius and check it against the handoff.

The command is ``lj_census_calibration 38 200 3800000 0.01``. It does not
read ``lj38.points``. That file is the published Cambridge geometry and is
not an input of this rule.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from workflow.scripts.seal_job import job_fields, seal

EXPECTED_RADIUS = "6.29391953012823502e-5"
BINARY_SHA256 = "eaf025d6e81d1076fd65a1ab155911007d599ab67c3716b12181e79cac073541"
LIBIRA_SHA256 = "c823944120a7d2cc536a23982fbefb7f75c6adef6d5689944405e1275453e583"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_sha(path: Path, expected: str, label: str) -> None:
    digest = _sha256(path)
    if digest != expected:
        raise SystemExit(f"{label} sha256 is {digest}, expected {expected}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--libira", type=Path, required=True)
    parser.add_argument("--signature", type=Path, required=True)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    args = parser.parse_args()
    if not args.binary.is_file():
        print("lj_census_calibration is missing", file=sys.stderr)
        return 2
    if not args.libira.is_file():
        print("libira.so is missing", file=sys.stderr)
        return 2
    _require_sha(args.binary, BINARY_SHA256, "lj_census_calibration")
    _require_sha(args.libira, LIBIRA_SHA256, "libira.so")
    # The handoff stores the binary with the mode bit stripped. The sha is the bytes.
    if not os.access(args.binary, os.X_OK):
        args.binary.chmod(args.binary.stat().st_mode | 0o755)
    args.signature.parent.mkdir(parents=True, exist_ok=True)
    args.pairs.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "RAYON_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "NUMEXPR_NUM_THREADS": "1",
            "LD_LIBRARY_PATH": str(args.libira.parent),
        }
    )
    completed = subprocess.run(
        [
            str(args.binary),
            "38",
            "200",
            "3800000",
            "0.01",
            str(args.pairs),
            str(args.signature),
        ],
        check=False,
        capture_output=True,
        env=env,
    )
    sys.stdout.buffer.write(completed.stdout)
    sys.stderr.buffer.write(completed.stderr)
    if completed.returncode != 0:
        return completed.returncode or 2
    payload = json.loads(args.signature.read_text(encoding="utf-8"))
    radius = payload["two_sample_calibration"]["census_radius"]
    expected = json.loads(EXPECTED_RADIUS)
    if radius != expected:
        print(
            f"census radius {radius!r} does not match {EXPECTED_RADIUS}",
            file=sys.stderr,
        )
        return 2
    status = {
        "anneal_commit": "3381f5763f54a2eba142ac5d7eeed261bae57b28",
        "attempts": payload["attempt_count"],
        "base_seed": payload["base_seed"],
        "binary_sha256": BINARY_SHA256,
        "census_radius": EXPECTED_RADIUS,
        "command": "lj_census_calibration 38 200 3800000 0.01 lj38.jsonl lj38.json",
        "distinct_count": payload["two_sample_calibration"]["distinct_count"],
        "identity_rejections": payload["identity_rejections"],
        "ira_commit": "4bb1319042d22181a7d86e342f809c055122865f",
        "launched": True,
        "libira_sha256": LIBIRA_SHA256,
        "measurement": True,
        "pairs": payload["pair_count"],
        "point_file_read_by_command": False,
        "quench_rejections": payload["quench_rejections"],
        "same_count": payload["two_sample_calibration"]["same_count"],
        "signature_digest": payload["signature_digest"],
        "source_rejections": payload["source_rejections"],
        "status": "produced-by-rule",
        "system": "lj38",
    }
    if status["pairs"] != 200 or status["same_count"] != 200:
        print("pair count is not 200", file=sys.stderr)
        return 2
    args.small_dir.mkdir(parents=True, exist_ok=True)
    (args.small_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (args.small_dir / "stdout.txt").write_bytes(completed.stdout)
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=3800000,
        budget=200,
        system="lj38",
        method="lj_occupancy_calibration",
        mechanism="census-radius",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(args.small_dir, None, None, fields)
    return 0


if __name__ == "__main__":
    sys.exit(main())
