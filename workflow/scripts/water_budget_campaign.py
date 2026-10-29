"""Charge the water polish against the 4000-call budget, and polish CREST.

The recorded polish arm spends 4000 search calls and then grants more for
LBFGS. CREST ``--opt extreme`` is a second process, so its energy+gradient
calls are not on that ledger. This campaign does not touch those seals.

A seed whose recorded polish is ``inside`` spent nothing after the search.
Its fair row is that seal: 4000 search calls and no polish. Every other
seed is replayed to count the LBFGS calls and the CREST calls, then run
again in a fresh process with ``WATER_POLISH_RESERVE`` held out of the
search. The fair total is at most 4000.

CREST's paired run already spent 4000. Its best trajectory frame, the
lowest Epot, is put through the same polish. That post-step is not taken
out of the 4000, which is the same arrangement as the recorded polish arm.
Shortening the saved MD would be a new CREST sample: the dynamics read OS
entropy, so a lower cap is not a prefix of this trajectory.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal
from pathlib import Path

from workflow.scripts.cells import shared_hardware_payload, split_xyz_frames

ROOT = Path(__file__).resolve().parents[2]
COUNT = 96
BUDGET = 4000
BINARY = ROOT / "results/water-env/bin/water_hexamer_fair"
CREST = ROOT / "results/water-env/bin/crest"
START = ROOT / "workflow/molecular/water-v10.xyz"
ISOMERS = ROOT / "workflow/molecular/isomers/gfn2"
SEAL_ROOT = ROOT / "results/molecular/h2o6/independent"
RAW_ROOT = ROOT / "results/raw/cells/water/h2o6/independent"
ACCOUNT_KEYS = (
    "search_calls",
    "polish_lbfgs_calls",
    "polish_crest_calls",
    "polish_reeval_calls",
    "polish_calls",
    "within_budget",
    "polish_only",
    "budget_slack",
    "external_polish",
    "force_calls",
    "hit",
    "best_energy",
    "wall_seconds",
    "isomer_gate_A",
    "isomer_reason",
    "start_source",
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_stdout(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    missing = [key for key in ACCOUNT_KEYS if key not in fields]
    if missing:
        raise RuntimeError(f"stdout missing {missing}")
    return fields


def _hit(value: str) -> bool:
    if value == "1":
        return True
    if value == "0":
        return False
    raise RuntimeError(f"hit is {value!r}")


def _env(seed: int) -> dict[str, str]:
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
    env["WATER_POLISH_EXTERNAL"] = "1"
    env["CREST_BIN"] = str(CREST.resolve())
    env.pop("WATER_FORCE_BUDGET", None)
    env.pop("WATER_POLISH_WITHIN_BUDGET", None)
    env.pop("WATER_POLISH_RESERVE", None)
    env.pop("WATER_POLISH_ONLY", None)
    env.pop("CREST_ENGRAD_CAP", None)
    env.pop("PAPER_SMOKE", None)
    return env


def _run(seed: int, cwd: Path, env: dict[str, str]) -> dict[str, str]:
    cwd.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [str(BINARY), "gfn2", "good_turing"],
        check=False,
        capture_output=True,
        cwd=cwd,
        env=env,
    )
    (cwd / "stdout.txt").write_bytes(completed.stdout)
    (cwd / "stderr.txt").write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr.decode("utf-8", errors="replace")[-1000:]
        raise RuntimeError(f"seed {seed} exited {completed.returncode}: {tail}")
    return _parse_stdout(completed.stdout.decode("utf-8", errors="replace"))


def _write(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    from workflow.scripts.seal_job import job_fields

    fields = job_fields(
        anneal_commit="36086e988c5a71c156ffcbde152bf321a6f5ef25",
        config_path=ROOT / "config" / "benchmarks.yaml",
        seed=int(row["seed"]),
        budget=BUDGET,
        system="h2o6",
        method=str(row["arm"]),
        mechanism="gfn2",
        mem_mb=16000,
        runtime_min=240,
    )
    (path.parent / "hw.json").write_text(
        json.dumps(fields, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _base_row(seed: int, arm: str, parsed: dict[str, str], binary: Path) -> dict:
    best = parsed["best_energy"]
    return {
        "arm": arm,
        "best_energy": best,
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "budget": BUDGET,
        "environment": "new",
        "external_polish": parsed["external_polish"],
        "force_count": int(parsed["force_calls"]),
        "hardware_sha256": shared_hardware_payload()[1],
        "hit": _hit(parsed["hit"]),
        "isomer_gate_A": parsed["isomer_gate_A"],
        "isomer_reason": parsed["isomer_reason"],
        "measurement": True,
        "polish_calls": int(parsed["polish_calls"]),
        "polish_crest_calls": int(parsed["polish_crest_calls"]),
        "polish_lbfgs_calls": int(parsed["polish_lbfgs_calls"]),
        "polish_only": int(parsed["polish_only"]),
        "polish_reeval_calls": int(parsed["polish_reeval_calls"]),
        "search_calls": int(parsed["search_calls"]),
        "seed": seed,
        "start_sha256": hashlib.sha256(START.read_bytes()).hexdigest(),
        "start_source": parsed["start_source"],
        "status": "produced-by-rule",
        "system": "h2o6",
        "wall_seconds": parsed["wall_seconds"],
        "window": "independent",
        "within_budget": int(parsed["within_budget"]),
        "budget_slack": int(parsed["budget_slack"]),
    }


def _check_replay(seed: int, parsed: dict[str, str], recorded: dict) -> None:
    if int(parsed["search_calls"]) != BUDGET:
        raise RuntimeError(f"seed {seed} replay search is {parsed['search_calls']}")
    if parsed["external_polish"] != recorded["external_polish"]:
        raise RuntimeError(
            f"seed {seed} replay polish {parsed['external_polish']} "
            f"!= {recorded['external_polish']}"
        )
    if int(parsed["force_calls"]) != int(recorded["force_count"]):
        raise RuntimeError(
            f"seed {seed} replay force {parsed['force_calls']} != {recorded['force_count']}"
        )
    if _hit(parsed["hit"]) != recorded["hit"]:
        raise RuntimeError(f"seed {seed} replay hit disagrees")
    if Decimal(parsed["best_energy"]) != Decimal(str(recorded["best_energy"])):
        raise RuntimeError(f"seed {seed} replay energy disagrees")
    water = int(parsed["polish_lbfgs_calls"]) + int(parsed["polish_reeval_calls"])
    if BUDGET + water != int(parsed["force_calls"]):
        raise RuntimeError(f"seed {seed} replay water calls do not add up")
    if int(parsed["within_budget"]) != 0 or int(parsed["polish_only"]) != 0:
        raise RuntimeError(f"seed {seed} replay was not the uncharged polish")
    if parsed["good_turing_saturated"] != "false":
        raise RuntimeError(f"seed {seed} replay saturated")


def _fair_from_inside(recorded: dict) -> dict:
    row = {
        "arm": "polish-fair",
        "best_energy": recorded["best_energy"],
        "binary_sha256": recorded["binary_sha256"],
        "budget": BUDGET,
        "budget_account": "complete",
        "budget_slack": 0,
        "environment": "new",
        "external_polish": "inside",
        "fair_source": "recorded-inside",
        "force_count": BUDGET,
        "hardware_sha256": recorded["hardware_sha256"],
        "hit": recorded["hit"],
        "isomer_gate_A": recorded["isomer_gate_A"],
        "isomer_reason": recorded["isomer_reason"],
        "measurement": True,
        "polish_calls": 0,
        "polish_crest_calls": 0,
        "polish_lbfgs_calls": 0,
        "polish_only": 0,
        "polish_reeval_calls": 0,
        "probe_external_polish": "inside",
        "probe_force_calls": BUDGET,
        "probe_polish_calls": 0,
        "probe_polish_crest_calls": 0,
        "probe_polish_lbfgs_calls": 0,
        "probe_polish_reeval_calls": 0,
        "probe_search_calls": BUDGET,
        "search_calls": BUDGET,
        "seed": recorded["seed"],
        "start_sha256": recorded["start_sha256"],
        "start_source": recorded["start_source"],
        "status": "produced-by-rule",
        "system": "h2o6",
        "total_calls": BUDGET,
        "wall_seconds": recorded["wall_seconds"],
        "window": "independent",
        "within_budget": 1,
    }
    return row


def _probe_fields(parsed: dict[str, str]) -> dict:
    return {
        "probe_external_polish": parsed["external_polish"],
        "probe_force_calls": int(parsed["force_calls"]),
        "probe_polish_calls": int(parsed["polish_calls"]),
        "probe_polish_crest_calls": int(parsed["polish_crest_calls"]),
        "probe_polish_lbfgs_calls": int(parsed["polish_lbfgs_calls"]),
        "probe_polish_reeval_calls": int(parsed["polish_reeval_calls"]),
        "probe_search_calls": int(parsed["search_calls"]),
    }


def fair_seed(seed: int) -> str:
    recorded = _load(SEAL_ROOT / "polish" / f"ensemble-{seed:04d}" / "status.json")
    dest = SEAL_ROOT / "polish-fair" / f"ensemble-{seed:04d}" / "status.json"
    if dest.is_file() and _load(dest).get("budget_account") == "complete":
        return f"{seed} fair cached"
    if recorded["external_polish"] == "inside":
        if int(recorded["force_count"]) != BUDGET:
            raise RuntimeError(f"seed {seed} inside seal spent {recorded['force_count']}")
        _write(dest, _fair_from_inside(recorded))
        return f"{seed} fair inside"
    replay_dir = RAW_ROOT / "polish-replay" / str(seed)
    replay = _run(seed, replay_dir, _env(seed))
    _check_replay(seed, replay, recorded)
    reserve = int(replay["polish_calls"])
    env = _env(seed)
    env["WATER_POLISH_WITHIN_BUDGET"] = "1"
    env["WATER_POLISH_RESERVE"] = str(reserve)
    fair = _run(seed, RAW_ROOT / "polish-fair" / str(seed), env)
    if int(fair["within_budget"]) != 1:
        raise RuntimeError(f"seed {seed} fair run was not within budget")
    if int(fair["search_calls"]) + int(fair["polish_calls"]) != int(fair["force_calls"]):
        raise RuntimeError(f"seed {seed} fair calls do not add up")
    if int(fair["force_calls"]) > BUDGET:
        raise RuntimeError(f"seed {seed} fair total {fair['force_calls']} exceeds {BUDGET}")
    if int(fair["search_calls"]) > BUDGET - reserve:
        raise RuntimeError(f"seed {seed} fair search exceeded the reserved budget")
    row = _base_row(seed, "polish-fair", fair, BINARY)
    row.update(_probe_fields(replay))
    row["budget_account"] = "complete"
    row["fair_source"] = "rerun"
    row["polish_reserve"] = reserve
    row["total_calls"] = int(fair["force_calls"])
    _write(dest, row)
    return f"{seed} fair {fair['external_polish']} total {fair['force_calls']}"


def _best_frame(seed: int) -> tuple[int, str, str]:
    trajectory = RAW_ROOT / "crest" / str(seed) / "crest_dynamics.trj"
    frames = split_xyz_frames(trajectory.read_text(encoding="utf-8", errors="replace"))
    if len(frames) != 180:
        raise RuntimeError(f"CREST seed {seed} has {len(frames)} frames")
    best_index = 0
    best_energy = None
    for index, frame in enumerate(frames):
        comment = frame.splitlines()[1]
        if "Epot" not in comment or "=" not in comment:
            raise RuntimeError(f"CREST seed {seed} frame {index} has no Epot")
        energy = Decimal(comment.split("=", 1)[1].strip())
        if best_energy is None or energy < best_energy:
            best_energy = energy
            best_index = index
    return best_index, frames[best_index], format(best_energy, "f")


def crest_polished_seed(seed: int) -> str:
    dest = SEAL_ROOT / "crest-polished" / f"ensemble-{seed:04d}" / "status.json"
    if dest.is_file() and _load(dest).get("budget_account") == "complete":
        return f"{seed} crest-polished cached"
    index, frame, epot = _best_frame(seed)
    cwd = RAW_ROOT / "crest-polished" / str(seed)
    cwd.mkdir(parents=True, exist_ok=True)
    start = cwd / "best-frame.xyz"
    start.write_text(frame, encoding="utf-8")
    env = _env(seed)
    env["WATER_POLISH_ONLY"] = "1"
    env["WATER_START_XYZ"] = str(start.resolve())
    parsed = _run(seed, cwd, env)
    if int(parsed["polish_only"]) != 1 or int(parsed["search_calls"]) != 0:
        raise RuntimeError(f"seed {seed} CREST polish did not skip the search")
    if int(parsed["within_budget"]) != 0:
        raise RuntimeError(f"seed {seed} CREST polish was charged against a search")
    row = _base_row(seed, "crest-polished", parsed, BINARY)
    polish_calls = int(parsed["polish_calls"])
    row.update(
        {
            "best_frame": index,
            "best_frame_epot_Eh": epot,
            "budget_account": "complete",
            "frames": 180,
            "md_calls": BUDGET,
            "total_calls": BUDGET + polish_calls,
        }
    )
    _write(dest, row)
    return f"{seed} crest-polished {parsed['external_polish']} polish {polish_calls}"


def _worker(kind: str, seed: int) -> str:
    try:
        if kind == "fair":
            return fair_seed(seed)
        if kind == "crest":
            return crest_polished_seed(seed)
        raise RuntimeError(kind)
    except Exception:
        raise RuntimeError(f"{kind} seed {seed}\n{traceback.format_exc()}") from None


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=COUNT)
    parser.add_argument("--kinds", default="fair,crest")
    args = parser.parse_args(argv)
    if not BINARY.is_file():
        raise SystemExit(f"missing {BINARY}")
    kinds = [item for item in args.kinds.split(",") if item]
    seeds = range(args.first, args.first + args.count)
    workers = len(os.sched_getaffinity(0))
    jobs = [(kind, seed) for kind in kinds for seed in seeds]
    failures = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(_worker, kind, seed): (kind, seed) for kind, seed in jobs}
        for future in as_completed(pending):
            kind, seed = pending[future]
            try:
                print(future.result(), flush=True)
            except Exception as error:
                failures.append(str(error))
                print(f"FAILED {kind} {seed}", flush=True)
    if failures:
        raise SystemExit("\n".join(failures[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
