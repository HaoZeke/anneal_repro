"""Budget-fair CREST plus polish on the 36086e98 water pin.

The uncharged crest-polished arm spends 4000 metadynamics calls and then
polishes without charging that work. This rule holds a fixed reserve out
of the 4000. The reserve is the largest polish call count on that arm.
CREST_ENGRAD_CAP is 4000 minus the reserve. The polish process leaves
WATER_POLISH_ONLY unset, sets WATER_POLISH_WITHIN_BUDGET=1, and sets
WATER_POLISH_RESERVE to that same reserve. Its search budget is the
reserve, so the search length is zero and the reserve is the polish cap.
A row total is the CREST energy and gradient count plus the polish
force count. The rule rejects a row above 4000.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from decimal import Decimal
from pathlib import Path

from workflow.lj_csm.hardware import host_machine
from workflow.scripts.water_independent_summary import GATE, _hit_contrast
from workflow.scripts.water_v7_summary import even_median_decimal

ROOT = Path(__file__).resolve().parents[2]
BUDGET = 4000
# The reserve is measured on the sealed uncharged polish, seeds 0-95.
# The search itself is seeds 0-191 so the paired tests have n=192.
PROBE_COUNT = 96
COUNT = 192
ANNEAL_COMMIT = "36086e988c5a71c156ffcbde152bf321a6f5ef25"
ENV_ROOT = ROOT / "results/water-env"
CREST = ENV_ROOT / "bin/crest"
POLISH_BIN = ENV_ROOT / "bin/water_hexamer_crest_fair"
START = ROOT / "workflow/molecular/water-v10.xyz"
ISOMERS = ROOT / "workflow/molecular/isomers/gfn2"
PROBE_ROOT = ROOT / "results/molecular/h2o6/independent/crest-polished"
PLAIN_CREST = ROOT / "results/molecular/h2o6/independent/crest"
FAIR_POLISH = ROOT / "results/molecular/h2o6/independent/polish-fair"
RAW = ROOT / "results/raw/cells/water/h2o6/crest-fair"
SEAL = ROOT / "results/molecular/h2o6/crest-fair"
TERMINAL = b"ok\n"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def measure_reserve(probe_root: Path = PROBE_ROOT) -> dict:
    """Largest uncharged polish on the crest-polished arm."""
    rows = []
    for seed in range(PROBE_COUNT):
        path = probe_root / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed or row.get("arm") != "crest-polished":
            raise SystemExit(f"{path} is not crest-polished seed {seed}")
        if int(row["md_calls"]) != BUDGET or int(row["within_budget"]) != 0:
            raise SystemExit(f"{path} is not the uncharged 4000-call arm")
        polish = int(row["polish_calls"])
        if int(row["total_calls"]) != BUDGET + polish:
            raise SystemExit(f"{path} total does not add")
        rows.append((polish, seed, path))
    polish, seed, path = max(rows)
    if polish <= 0 or polish >= BUDGET:
        raise SystemExit(f"reserve {polish} is outside 1..{BUDGET - 1}")
    if probe_root == PROBE_ROOT:
        tracked = ROOT / "provenance/water/crest-polished-seed-13-status.json"
        recorded = _load(tracked)
        if int(recorded["polish_calls"]) != polish or int(recorded["seed"]) != seed:
            raise SystemExit("tracked probe row does not match the measured reserve")
        source = "provenance/water/crest-polished-seed-13-status.json"
    else:
        try:
            source = str(path.relative_to(ROOT))
        except ValueError:
            source = str(path)
    return {
        "reserve": polish,
        "seed": seed,
        "source": source,
        "source_line": 20,
        "crest_engrad_cap": BUDGET - polish,
        "n": PROBE_COUNT,
    }


def _frames(text: str) -> list[str]:
    lines = text.splitlines()
    index = 0
    found: list[str] = []
    while index < len(lines):
        raw = lines[index].strip()
        if not raw:
            index += 1
            continue
        try:
            count = int(raw)
        except ValueError:
            index += 1
            continue
        block = lines[index : index + 2 + count]
        if len(block) < 2 + count:
            break
        found.append("\n".join(block) + "\n")
        index += 2 + count
    return found


def _best_frame(trajectory: Path) -> tuple[int, str]:
    frames = _frames(trajectory.read_text(encoding="utf-8", errors="replace"))
    if not frames:
        raise RuntimeError(f"{trajectory} has no frames")
    best_index = 0
    best_energy: Decimal | None = None
    best = frames[0]
    for index, frame in enumerate(frames):
        comment = frame.splitlines()[1]
        if "Epot" not in comment or "=" not in comment:
            raise RuntimeError(f"{trajectory} frame {index} has no Epot")
        energy = Decimal(comment.split("=", 1)[1].strip())
        if best_energy is None or energy < best_energy:
            best_energy = energy
            best_index = index
            best = frame
    return best_index, best


def _engrad_calls(text: str) -> int | None:
    found = None
    for line in text.splitlines():
        for marker in (
            "Total number of energy+grad calls:",
            "CREST_ENGRAD_CAP reached, energy+gradient calls",
        ):
            if marker not in line:
                continue
            number = line.split(marker, 1)[1].strip().split()[0]
            found = int(number)
    return found


def _fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    return fields


def _base_env() -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "RAYON_NUM_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[key] = "1"
    lib = ENV_ROOT / "lib"
    gnu = lib / "x86_64-linux-gnu"
    env["LD_LIBRARY_PATH"] = f"{lib}:{gnu}"
    env["RGPOT_XTB_ENGINE"] = str(lib / "libxtb_engine.so")
    env["TBLITE_BUILD"] = "fa8a4416e8fe093d0075bc10ac875494c2a449a9"
    env.pop("WATER_POLISH_ONLY", None)
    return env


def _run_crest(seed: int, cap: int, cwd: Path) -> tuple[int, float, int]:
    cwd.mkdir(parents=True, exist_ok=True)
    (cwd / "water.xyz").write_bytes(START.read_bytes())
    env = _base_env()
    env["CREST_ENGRAD_CAP"] = str(cap)
    started = time.perf_counter()
    completed = subprocess.run(
        [str(CREST), "water.xyz", "-T", "1"],
        check=False,
        capture_output=True,
        cwd=cwd,
        env=env,
    )
    wall = time.perf_counter() - started
    (cwd / "stdout.txt").write_bytes(completed.stdout)
    (cwd / "stderr.txt").write_bytes(completed.stderr)
    text = completed.stdout.decode("utf-8", errors="replace")
    calls = _engrad_calls(text)
    if calls is None:
        raise RuntimeError(f"seed {seed} CREST printed no energy+gradient count")
    if calls > cap:
        raise RuntimeError(f"seed {seed} CREST calls {calls} exceed cap {cap}")
    if not (cwd / "crest_dynamics.trj").is_file():
        raise RuntimeError(f"seed {seed} CREST wrote no trajectory")
    return calls, wall, completed.returncode


def _run_polish(seed: int, frame: str, reserve: int, cwd: Path) -> dict[str, str]:
    cwd.mkdir(parents=True, exist_ok=True)
    start = cwd / "best-frame.xyz"
    start.write_text(frame, encoding="utf-8")
    env = _base_env()
    env.pop("CREST_ENGRAD_CAP", None)
    env["WATER_POLISH_EXTERNAL"] = "1"
    env["WATER_POLISH_WITHIN_BUDGET"] = "1"
    env["WATER_POLISH_RESERVE"] = str(reserve)
    env["WATER_FORCE_BUDGET"] = str(reserve)
    env["WATER_SEED_COUNT"] = "1"
    env["WATER_SEED_FIRST"] = str(seed)
    env["WATER_ISOMER_DIR"] = str(ISOMERS.resolve())
    env["WATER_START_XYZ"] = str(start.resolve())
    env["CREST_BIN"] = str(CREST.resolve())
    env.pop("WATER_POLISH_ONLY", None)
    completed = subprocess.run(
        [str(POLISH_BIN), "gfn2", "good_turing"],
        check=False,
        capture_output=True,
        cwd=cwd,
        env=env,
    )
    (cwd / "stdout.txt").write_bytes(completed.stdout)
    (cwd / "stderr.txt").write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr.decode("utf-8", errors="replace")[-600:]
        raise RuntimeError(f"seed {seed} polish exited {completed.returncode}: {tail}")
    fields = _fields(completed.stdout.decode("utf-8", errors="replace"))
    if fields.get("isomer_gate_A") != GATE:
        raise RuntimeError(f"seed {seed} gate {fields.get('isomer_gate_A')}")
    if fields.get("polish_only") not in {None, "0"}:
        raise RuntimeError(f"seed {seed} set WATER_POLISH_ONLY")
    return fields


def _one(seed: int, reserve: int, cap: int) -> dict:
    crest_dir = RAW / "crest" / str(seed)
    calls, crest_wall, _code = _run_crest(seed, cap, crest_dir)
    index, frame = _best_frame(crest_dir / "crest_dynamics.trj")
    polish = _run_polish(seed, frame, reserve, RAW / "polish" / str(seed))
    polish_calls = int(polish["force_calls"])
    if polish_calls > reserve:
        raise RuntimeError(f"seed {seed} polish {polish_calls} exceeds reserve {reserve}")
    total = calls + polish_calls
    if total > BUDGET:
        raise RuntimeError(f"seed {seed} total {total} exceeds {BUDGET}")
    hit_text = polish.get("hit", "")
    if hit_text not in {"0", "1"}:
        raise RuntimeError(f"seed {seed} hit {hit_text!r}")
    return {
        "arm": "crest-fair",
        "anneal_commit": ANNEAL_COMMIT,
        "best_energy": polish.get("best_energy"),
        "best_frame": index,
        "budget": BUDGET,
        "crest_calls": calls,
        "crest_engrad_cap": cap,
        "crest_wall_seconds": f"{crest_wall:.6f}",
        "external_polish": polish.get("external_polish", ""),
        "force_count": total,
        "hit": hit_text == "1",
        "isomer_gate_A": polish["isomer_gate_A"],
        "polish_calls": polish_calls,
        "polish_reserve": reserve,
        "polish_wall_seconds": polish.get("wall_seconds", ""),
        "search_calls": int(polish["search_calls"]) if "search_calls" in polish else None,
        "seed": seed,
        "total_calls": total,
        "wall_seconds": f"{crest_wall + float(polish.get('wall_seconds') or 0):.6f}",
        "within_budget": 1,
    }


def _assert_rows(rows: list[dict], reserve: int, cap: int) -> None:
    if len(rows) != COUNT:
        raise SystemExit(f"expected {COUNT} rows, found {len(rows)}")
    for row in rows:
        if int(row["crest_engrad_cap"]) != cap or int(row["polish_reserve"]) != reserve:
            raise SystemExit(f"seed {row['seed']} was not run at the fixed reserve")
        if int(row["total_calls"]) != int(row["crest_calls"]) + int(row["polish_calls"]):
            raise SystemExit(f"seed {row['seed']} calls do not add")
        if int(row["total_calls"]) > BUDGET or int(row["crest_calls"]) > cap:
            raise SystemExit(f"seed {row['seed']} total {row['total_calls']} exceeds {BUDGET}")
        if row["isomer_gate_A"] != GATE:
            raise SystemExit(f"seed {row['seed']} gate {row['isomer_gate_A']}")


def _paired(rows: list[dict], other_root: Path, arm: str, difference: str) -> dict:
    other = []
    for seed in range(COUNT):
        path = other_root / f"ensemble-{seed:04d}" / "status.json"
        row = _load(path)
        if int(row["seed"]) != seed:
            raise SystemExit(f"{path} seed is {row['seed']}")
        other.append(row)
    contrast = _hit_contrast(rows, other, first_arm="crest-fair", second_arm=arm)
    contrast["difference"] = difference
    contrast["other_arm"] = arm
    contrast["other_hits"] = sum(1 for row in other if row["hit"])
    return contrast


def _median_wall(rows: list[dict], key: str = "wall_seconds") -> str:
    values = [Decimal(str(row[key])) for row in rows]
    return format(even_median_decimal(values), "f")


def _os_record() -> dict:
    os_path = ROOT / "provenance/water/os-release.txt"
    kernel_path = ROOT / "provenance/water/kernel.txt"
    pretty = os_path.read_text(encoding="utf-8").splitlines()[0]
    kernel = kernel_path.read_text(encoding="utf-8").splitlines()[0].split()[2]
    host = host_machine()
    return {
        "os": pretty.split("=", 1)[1].strip().strip('"'),
        "os_source": {"file": "provenance/water/os-release.txt", "line": 1},
        "kernel": kernel,
        "kernel_source": {"file": "provenance/water/kernel.txt", "line": 1},
        "cpu_model": host["model"],
        "cpu_model_name": host["cpu_model_name"],
        "cores": host["cores"],
        "memory_kib": host["memory_kib"],
    }


def summarize(rows: list[dict], probe: dict) -> dict:
    _assert_rows(rows, probe["reserve"], probe["crest_engrad_cap"])
    hits = sum(1 for row in rows if row["hit"])
    return {
        "anneal_commit": ANNEAL_COMMIT,
        "budget": BUDGET,
        "campaign": "crest-fair",
        "crest_engrad_cap": probe["crest_engrad_cap"],
        "hit_threshold": GATE,
        "hits": hits,
        "n": COUNT,
        "paired": {
            "plain_crest": _paired(
                rows, PLAIN_CREST, "plain CREST", "crest-fair minus plain CREST"
            ),
            "budget_fair_anneal_polish": _paired(
                rows,
                FAIR_POLISH,
                "budget-fair anneal polish",
                "crest-fair minus budget-fair anneal polish",
            ),
        },
        "reserve": probe,
        "role": "paper",
        "rows": rows,
        "wall_median_s": _median_wall(rows),
    }


def _write_seal(report: dict, host: dict) -> None:
    if SEAL.exists():
        for path in sorted(SEAL.rglob("*"), reverse=True):
            if path.is_file() and path.name != "SHA256SUMS":
                path.unlink()
    SEAL.mkdir(parents=True, exist_ok=True)
    from workflow.scripts.seal_job import job_fields

    for row in report["rows"]:
        dest = SEAL / f"seed-{int(row['seed']):04d}"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "status.json").write_text(
            json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        fields = job_fields(
            anneal_commit=ANNEAL_COMMIT,
            config_path=ROOT / "config" / "benchmarks.yaml",
            seed=int(row["seed"]),
            budget=BUDGET,
            system="h2o6",
            method="crest-fair",
            mechanism="gfn2",
            mem_mb=16000,
            runtime_min=240,
        )
        (dest / "hw.json").write_text(
            json.dumps(fields, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    summary = {key: value for key, value in report.items() if key != "rows"}
    summary["max_total_calls"] = max(int(row["total_calls"]) for row in report["rows"])
    summary["wall_median_plain_crest_s"] = _median_wall(
        [_load(PLAIN_CREST / f"ensemble-{seed:04d}" / "status.json") for seed in range(COUNT)]
    )
    summary["wall_median_budget_fair_anneal_polish_s"] = _median_wall(
        [_load(FAIR_POLISH / f"ensemble-{seed:04d}" / "status.json") for seed in range(COUNT)]
    )
    (SEAL / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    provenance = (
        f"anneal_commit={ANNEAL_COMMIT}\n"
        "anneal_pin_source=vendored anneal tree plus workflow/molecular/water-36086.patch\n"
        "rule=water_crest_fair\n"
        f"reserve={report['reserve']['reserve']}\n"
        "reserve_rule=maximum polish_calls on the uncharged crest-polished arm\n"
        f"reserve_seed={report['reserve']['seed']}\n"
        f"reserve_source={report['reserve']['source']}\n"
        f"crest_engrad_cap={report['crest_engrad_cap']}\n"
        "crest_engrad_cap_rule=4000 minus reserve\n"
        "WATER_POLISH_ONLY=unset\n"
        "WATER_POLISH_WITHIN_BUDGET=1\n"
        f"WATER_POLISH_RESERVE={report['reserve']['reserve']}\n"
        f"hits={summary['hits']}/{COUNT}\n"
        f"mcnemar_plain_crest={summary['paired']['plain_crest']['mcnemar_exact_p']}\n"
        "mcnemar_budget_fair_anneal_polish="
        f"{summary['paired']['budget_fair_anneal_polish']['mcnemar_exact_p']}\n"
        f"wall_median_s={summary['wall_median_s']}\n"
        f"hit_threshold={GATE}\n"
    )
    (SEAL / "PROVENANCE").write_text(provenance, encoding="utf-8")
    supplement = {
        "additive": True,
        "rule": "water_crest_fair",
        "seal": "results/molecular/h2o6/crest-fair/summary.json",
        "engine": {
            "tblite": {
                "api_version": {
                    "value": "700",
                    "source": {"file": "provenance/water/anneal-seed-0-stderr.txt", "line": 1},
                },
                "source_commit": {
                    "value": "fa8a4416e8fe093d0075bc10ac875494c2a449a9",
                    "source": {"file": "provenance/water/anneal-seed-0-stderr.txt", "line": 2},
                },
                "library": {
                    "value": "libtblite.so.0.7.0",
                    "source": {"file": "provenance/water/anneal-seed-0-stderr.txt", "line": 3},
                },
            },
            "crest": {
                "version": {
                    "value": "3.0.2",
                    "source": {"file": "provenance/water/crest-seed-0-stdout.txt", "line": 12},
                },
                "commit": {
                    "value": "af7eb9927e2b36e24b14055f9eba3bea5be0014e",
                    "source": {"file": "provenance/water/ENVIRONMENT.txt", "line": 13},
                },
            },
            "xtb_version": {
                "value": None,
                "recovered": False,
                "reason": "The loader manifest sets build_identity to null. pixi.lock has no xtb package.",
            },
        },
        "hit_threshold": {
            "name": "hit threshold",
            "value": GATE,
            "source": {"file": "provenance/water/anneal-seed-0-stdout.txt", "line": 22},
            "reason": {
                "value": "half the minimum inter-reference IRA RMSD",
                "source": {"file": "provenance/water/anneal-seed-0-stdout.txt", "line": 24},
            },
        },
        "host": host,
        "reserve": report["reserve"],
    }
    (SEAL / "PROVENANCE-supplement.json").write_text(
        json.dumps(supplement, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (SEAL / "TERMINAL_OK").write_bytes(TERMINAL)
    sums = SEAL / "SHA256SUMS"
    if sums.exists():
        sums.unlink()
    records = []
    for path in sorted(SEAL.rglob("*")):
        if path.is_file():
            relative = "./" + path.relative_to(SEAL).as_posix()
            records.append(f"{_sha256(path)}  {relative}\n")
    records.sort()
    sums.write_text("".join(records), encoding="utf-8")


def run_campaign() -> dict:
    if not CREST.is_file() or not POLISH_BIN.is_file():
        raise SystemExit("the water CREST stack or the fair polish binary is missing")
    probe = measure_reserve()
    from concurrent.futures import ProcessPoolExecutor, as_completed

    rows: list[dict | None] = [None] * COUNT
    pending_seeds = []
    for seed in range(COUNT):
        status = SEAL / f"seed-{seed:04d}" / "status.json"
        if status.is_file():
            row = _load(status)
            if int(row["total_calls"]) > BUDGET:
                raise SystemExit(f"seed {seed} total {row['total_calls']} exceeds {BUDGET}")
            rows[seed] = row
        else:
            pending_seeds.append(seed)
    if pending_seeds:
        workers = min(8, os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pending = {
                pool.submit(_one, seed, probe["reserve"], probe["crest_engrad_cap"]): seed
                for seed in pending_seeds
            }
            for future in as_completed(pending):
                seed = pending[future]
                rows[seed] = future.result()
                dest = SEAL / f"seed-{seed:04d}"
                dest.mkdir(parents=True, exist_ok=True)
                (dest / "status.json").write_text(
                    json.dumps(rows[seed], indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                print(
                    f"seed {seed} total {rows[seed]['total_calls']} hit {int(rows[seed]['hit'])}",
                    flush=True,
                )
    done = [row for row in rows if row is not None]
    report = summarize(done, probe)
    _assert_rows(done, probe["reserve"], probe["crest_engrad_cap"])
    host = _os_record()
    _write_seal(report, host)
    return report


def main() -> int:
    report = run_campaign()
    view = {key: value for key, value in report.items() if key != "rows"}
    print(json.dumps(view, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
