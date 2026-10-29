"""One paper_controls seed from anneal 66f64a69.

PAPER_ONE_SEED skips the other seeds in the driver loop. The seed that
runs is the same search as a full block. The commit line is git rev-parse
HEAD of ANNEAL_GIT_DIR when that directory is present.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload
from workflow.scripts.lj_hit_scoring_summary import parse_control_log

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "66f64a691a77335bc89ff20a100f3c010257855f"


def _env(seed: int, out_path: Path) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "RAYON_NUM_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[key] = "1"
    env["PAPER_ONE_SEED"] = str(seed)
    env["PAPER_OUT"] = str(out_path)
    env.pop("PAPER_SMOKE", None)
    git_dir = Path(env.get("ANNEAL_GIT_DIR", "<tmp>/anneal-66/.git"))
    if git_dir.is_dir():
        env["GIT_DIR"] = str(git_dir)
    return env


def run_cell(binary: Path, system: str, preset: str, seed: int, out_dir: Path) -> dict:
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "stdout.txt"
    env = _env(seed, log_path)
    completed = subprocess.run(
        [str(binary), system, preset],
        check=False,
        capture_output=True,
        env=env,
        cwd=out_dir,
    )
    (out_dir / "stderr.txt").write_bytes(completed.stderr)
    text = completed.stdout.decode("utf-8", errors="replace")
    if completed.returncode != 0:
        raise SystemExit(
            f"{system} {preset} seed {seed} exited {completed.returncode}: "
            f"{completed.stderr.decode('utf-8', errors='replace')[-500:]}"
        )
    if not log_path.is_file():
        log_path.write_text(text, encoding="utf-8")
    header, seeds = parse_control_log(log_path.read_text(encoding="utf-8"))
    rows = [row for row in seeds if row["seed"] == seed]
    if len(rows) != 1:
        raise SystemExit(f"{system} {preset} seed {seed} produced {len(rows)} rows")
    row = rows[0]
    if header.get("commit") not in {COMMIT, "unknown"}:
        raise SystemExit(f"commit line is {header.get('commit')}")
    hardware, digest = shared_hardware_payload()
    (out_dir / "hw.json").write_text(hardware, encoding="utf-8")
    binary_sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    rustc_path = Path(str(binary) + ".rustc")
    rustc = rustc_path.read_text(encoding="utf-8").strip() if rustc_path.is_file() else ""
    status = {
        "anneal_commit": COMMIT,
        "best": row["best"],
        "binary_sha256": binary_sha,
        "commit_line": header.get("commit"),
        "config_digest": header.get("config_digest"),
        "cpu_model": header.get("cpu_model"),
        "driver": "paper_controls",
        "engine_digest": header.get("engine_digest"),
        "force_count": row["force_count"],
        "force_to_hit": row["force_to_hit"],
        "generations": row["generations"],
        "hardware_sha256": digest,
        "hit": row["hit"],
        "preset": preset,
        "reference": header.get("reference"),
        "rustc": rustc,
        "seed": seed,
        "status": "produced-by-rule",
        "system": system,
        "wall_seconds": row["wall_seconds"],
    }
    (out_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return status


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--system", required=True)
    parser.add_argument("--preset", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    run_cell(args.binary.resolve(), args.system, args.preset, args.seed, args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
