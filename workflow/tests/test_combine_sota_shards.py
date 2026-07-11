from __future__ import annotations

import csv
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
ANNEAL = ROOT / "anneal"
SCRIPT = ROOT / "workflow" / "scripts" / "combine_sota_shards.py"
FIELDNAMES = [
    "problem",
    "dim",
    "method",
    "seed",
    "initial",
    "best",
    "evals",
    "objective_evals",
    "grad_evals",
    "status",
]


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_combiner(tmp_path: Path, *inputs: Path) -> subprocess.CompletedProcess[str]:
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "problem,kind,dim\nP,unconstrained,2\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ANNEAL)
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            *(str(path) for path in inputs),
            "--out",
            str(tmp_path / "combined.csv"),
            "--manifest",
            str(manifest),
            "--methods",
            "portfolio",
            "--seeds",
            "1",
            "--max-problems",
            "1",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_combiner_rejects_identical_duplicate_cells(tmp_path: Path) -> None:
    row = {
        "problem": "P",
        "dim": 2,
        "method": "portfolio",
        "seed": 0,
        "initial": 10.0,
        "best": 1.0,
        "evals": 8000,
        "objective_evals": 8000,
        "grad_evals": 0,
        "status": "ok",
    }
    first = tmp_path / "first.csv"
    second = tmp_path / "second.csv"
    write_csv(first, [row])
    write_csv(second, [row])

    result = run_combiner(tmp_path, first, second)

    assert result.returncode != 0
    assert "duplicate SOTA cell" in result.stderr


def test_combiner_rejects_inconsistent_work_accounting(tmp_path: Path) -> None:
    shard = tmp_path / "shard.csv"
    write_csv(
        shard,
        [
            {
                "problem": "P",
                "dim": 2,
                "method": "portfolio",
                "seed": 0,
                "initial": 10.0,
                "best": 1.0,
                "evals": 8,
                "objective_evals": 6,
                "grad_evals": 1,
                "status": "ok",
            }
        ],
    )

    result = run_combiner(tmp_path, shard)

    assert result.returncode != 0
    assert "inconsistent work accounting" in result.stderr
