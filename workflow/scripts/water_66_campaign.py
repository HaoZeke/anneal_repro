"""Default and budget-fair water arms on anneal 66f64a69.

The independent sample set WATER_START_XYZ. On 66f64a69 that file is
repacked from the rigid template when the centred monomers match, so the
start is not the sealed sample's absolute coordinates. The default arm
leaves WATER_POLISH_EXTERNAL unset. answer_gradient stays 0, and the
search does not grant a post-step.

The fair arm is the external polish with the measured polish cost held
out of the search. Crest's energy+gradient calls are charged. A fresh
process is required: tblite reuses the SCC density inside one process.
A probe whose polish cost is zero is already inside the budget, and that
row is the fair row.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload

ROOT = Path(__file__).resolve().parents[2]
COUNT = 96
BUDGET = 4000
GATE = "0.784112"
START = ROOT / "workflow/molecular/water-v10.xyz"
ISOMERS = ROOT / "workflow/molecular/isomers/gfn2"
BINARY = ROOT / "results/water-env/bin/water_hexamer_66"
CREST = ROOT / "results/water-env/bin/crest"
OUT = ROOT / "results/molecular/h2o6/hit-scoring-66"
RESERVE_KEYS = (
    "phase_lbfgs_calls",
    "external_polish_calls",
    "phase_crest_check_calls",
    "phase_lbfgs2_calls",
)


def parse_seed(text: str, seed: int) -> dict[str, str]:
    header: dict[str, str] = {}
    block: dict[str, str] = {}
    capture = False
    seen = False
    for line in text.splitlines():
        if line == f"seed: {seed}":
            capture = True
            seen = True
            continue
        if capture and line.startswith("seed: "):
            break
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        if capture:
            block[key] = value
        elif not seen:
            header[key] = value
    if not seen:
        raise RuntimeError(f"stdout has no seed {seed}")
    block["budget"] = header.get("budget", "")
    return block


def polish_reserve(parsed: dict[str, str]) -> int:
    return sum(int(parsed[key]) for key in RESERVE_KEYS)


def _env(seed: int, *, polish: bool, reserve: int | None) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "RAYON_NUM_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[key] = "1"
    lib = BINARY.resolve().parent.parent / "lib"
    gnu = lib / "x86_64-linux-gnu"
    env["LD_LIBRARY_PATH"] = f"{lib}:{gnu}" if gnu.is_dir() else str(lib)
    env["RGPOT_XTB_ENGINE"] = str(lib / "libxtb_engine.so")
    env["WATER_SEED_COUNT"] = "1"
    env["WATER_SEED_FIRST"] = str(seed)
    env["WATER_ISOMER_DIR"] = str(ISOMERS.resolve())
    env["WATER_START_XYZ"] = str(START.resolve())
    env.pop("PAPER_SMOKE", None)
    env.pop("WATER_FORCE_BUDGET", None)
    env.pop("WATER_POLISH_ONLY", None)
    env.pop("CREST_ENGRAD_CAP", None)
    if polish:
        env["WATER_POLISH_EXTERNAL"] = "1"
        env["CREST_BIN"] = str(CREST.resolve())
    else:
        env.pop("WATER_POLISH_EXTERNAL", None)
        env.pop("CREST_BIN", None)
    if reserve is None:
        env.pop("WATER_POLISH_WITHIN_BUDGET", None)
        env.pop("WATER_POLISH_RESERVE", None)
    else:
        env["WATER_POLISH_WITHIN_BUDGET"] = "1"
        env["WATER_POLISH_RESERVE"] = str(reserve)
    return env


def _run(seed: int, cwd: Path, env: dict[str, str], binary: Path) -> dict[str, str]:
    cwd.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [str(binary), "gfn2", "good_turing"],
        check=False,
        capture_output=True,
        cwd=cwd,
        env=env,
    )
    (cwd / "stdout.txt").write_bytes(completed.stdout)
    (cwd / "stderr.txt").write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr.decode("utf-8", errors="replace")[-800:]
        raise RuntimeError(f"seed {seed} exited {completed.returncode}: {tail}")
    parsed = parse_seed(completed.stdout.decode("utf-8", errors="replace"), seed)
    if parsed.get("isomer_gate_A") != GATE:
        raise RuntimeError(f"seed {seed} gate {parsed.get('isomer_gate_A')}")
    if parsed.get("budget") != str(BUDGET):
        raise RuntimeError(f"seed {seed} budget {parsed.get('budget')}")
    if parsed.get("hit") not in {"0", "1"}:
        raise RuntimeError(f"seed {seed} hit {parsed.get('hit')}")
    return parsed


def _row(seed: int, arm: str, parsed: dict[str, str], binary: Path, extra: dict) -> dict:
    hardware, digest = shared_hardware_payload()
    row = {
        "arm": arm,
        "anneal_commit": "66f64a691a77335bc89ff20a100f3c010257855f",
        "best_energy": parsed["best_energy"],
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "budget": BUDGET,
        "external_polish": parsed["external_polish"],
        "external_polish_calls": int(parsed["external_polish_calls"]),
        "force_count": int(parsed["force_calls"]),
        "hardware_sha256": digest,
        "hit": parsed["hit"] == "1",
        "isomer_gate_A": parsed["isomer_gate_A"],
        "phase_crest_check_calls": int(parsed["phase_crest_check_calls"]),
        "phase_lbfgs2_calls": int(parsed["phase_lbfgs2_calls"]),
        "phase_lbfgs_calls": int(parsed["phase_lbfgs_calls"]),
        "seed": seed,
        "start_sha256": hashlib.sha256(START.read_bytes()).hexdigest(),
        "start_spread_steps": int(parsed["start_spread_steps"]),
        "status": "produced-by-rule",
        "wall_seconds": parsed["wall_seconds"],
    }
    row.update(extra)
    return row


def _write(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _done(path: Path) -> bool:
    if not path.is_file():
        return False
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("status") == "produced-by-rule" and payload.get("budget") == BUDGET


def run_seed(seed: int) -> str:
    binary = BINARY.resolve()
    raw = ROOT / "results/raw/cells/water/h2o6/hit-scoring-66"
    default_path = OUT / "default" / f"seed-{seed:04d}.json"
    probe_path = OUT / "probe" / f"seed-{seed:04d}.json"
    fair_path = OUT / "fair" / f"seed-{seed:04d}.json"
    if not _done(default_path):
        parsed = _run(seed, raw / "default" / f"seed-{seed:04d}", _env(seed, polish=False, reserve=None), binary)
        if int(parsed["force_calls"]) > BUDGET:
            raise RuntimeError(f"default seed {seed} spent {parsed['force_calls']}")
        _write(default_path, _row(seed, "default", parsed, binary, {"polish_reserve": 0}))
    if not _done(probe_path):
        parsed = _run(seed, raw / "probe" / f"seed-{seed:04d}", _env(seed, polish=True, reserve=None), binary)
        reserve = polish_reserve(parsed)
        _write(
            probe_path,
            _row(seed, "probe", parsed, binary, {"polish_reserve": reserve}),
        )
    else:
        reserve = int(json.loads(probe_path.read_text(encoding="utf-8"))["polish_reserve"])
    if _done(fair_path):
        return f"{seed} skipped"
    if reserve == 0:
        probe = json.loads(probe_path.read_text(encoding="utf-8"))
        probe["arm"] = "fair"
        probe["fair_source"] = "probe-no-polish"
        if int(probe["force_count"]) > BUDGET:
            raise RuntimeError(f"fair seed {seed} probe spent {probe['force_count']}")
        _write(fair_path, probe)
        return f"{seed} inside"
    parsed = _run(
        seed,
        raw / "fair" / f"seed-{seed:04d}",
        _env(seed, polish=True, reserve=reserve),
        binary,
    )
    if int(parsed["force_calls"]) > BUDGET:
        raise RuntimeError(f"fair seed {seed} spent {parsed['force_calls']} reserve {reserve}")
    _write(
        fair_path,
        _row(
            seed,
            "fair",
            parsed,
            binary,
            {"fair_source": "within-budget", "polish_reserve": reserve},
        ),
    )
    return f"{seed} fair {reserve}"


def main() -> int:
    if not BINARY.is_file():
        raise SystemExit(f"missing {BINARY}")
    if not CREST.is_file():
        raise SystemExit(f"missing {CREST}")
    workers = int(os.environ.get("WATER_66_WORKERS", "0"))
    if workers <= 0:
        workers = min(6, len(os.sched_getaffinity(0)) or 1)
    pending = list(range(COUNT))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(run_seed, seed): seed for seed in pending}
        for future in as_completed(futures):
            print(future.result(), flush=True)
    _hardware, digest = shared_hardware_payload()
    print(f"hardware {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
