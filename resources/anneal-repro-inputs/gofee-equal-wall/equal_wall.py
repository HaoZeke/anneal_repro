"""Equal-wall GOFEE scoring on LJ38 and LJ75.

Competitor full runs and the GOFEE wall cap are measured on this machine.
One process is pinned to one CPU. Thread counts are 1.

GMIN is serial basin-hopping from templates/gmin/lj38-bh.toml and
templates/gmin/lj75-bh.toml: one replica, seed 20261018 plus the start
index, stop on TARGET or the template failure cap.

Anneal 0.11.1 arms are cluster_search recommended and communicating.
The budget argument is 400000, the default of examples/lj_cluster_search
when its budget argument is omitted. The call returns when that budget
is spent.

GOFEE uses templates/agox/lj38-gofee.toml and lj75-gofee.toml: seed
314159 plus the start index, the problem reference energy, and the
problem window 0.001. The per-start stop is the wall budget.
"""

from __future__ import annotations

import contextlib
import csv
import json
import math
import os
import statistics
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["BLIS_NUM_THREADS"] = "1"
os.environ["RAYON_NUM_THREADS"] = "1"
os.environ["MPLBACKEND"] = "Agg"

ROOT = Path("/workspace")
HANDOFF = Path("/cursor/stores/bot/handoff/agox-gofee-equal-wall")
WORK = Path("/tmp/equal-wall")
GMIN_BINARY = Path("/tmp/gmin-build/GMIN")
TARBALL = Path("/tmp/wales-src/svn.tar.bz2")
TARBALL_SHA256 = "e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd"
SVNREV = "74b0d769e64f96fffbf266fa44d5af097f493dd5"
PIN_SHA256 = "02aaf45245af7b521b5792fa77ffa364f67d756327ea9e4ecf580c4b6f83e24f"
PIN_SVNREV = "df8da599267534fbe43a250e578f7396a7946311"
ANNEAL_BUDGET = 400_000
ANNEAL_ARMS = ("recommended", "communicating")
WINDOW = 0.001
NSTART = {"lj38": 100, "lj75": 200}
PROBLEM_ID = {"lj38": "globalopt/lj38", "lj75": "globalopt/lj75"}
Z95 = 1.959963984540054

COMPETITOR_FIELDS = [
    "system",
    "code",
    "arm",
    "index",
    "start",
    "seed",
    "wall_s",
    "force_calls",
    "energy_calls",
    "gradient_calls",
    "success",
    "energy",
    "gap",
    "reference_energy",
    "method_reference",
    "method_success",
    "budget",
    "cap",
    "cpu",
    "gate_wall_s",
    "error",
]

GOFEE_FIELDS = [
    "system",
    "index",
    "start",
    "seed",
    "wall_budget_s",
    "wall_s",
    "success",
    "energy",
    "gap",
    "reference_energy",
    "force_calls",
    "iterations",
    "gp_fit_s",
    "relax_s",
    "potential_s",
    "other_s",
    "cpu",
    "error",
]

GA_FIELDS = [
    "system",
    "index",
    "start",
    "seed",
    "stored",
    "success",
    "force_calls",
    "energy",
    "gap",
    "reference_energy",
    "cap",
    "wall_s",
    "wall_source",
]


class WallStop(BaseException):
    """The GOFEE start reached its wall budget.

    BaseException so an AGOX ``except Exception`` does not swallow the stop.
    """


CLOCK = {"potential": 0.0, "gp": 0.0, "relax": 0.0}
DEADLINE = {"t": math.inf}
PATCHED = {"done": False}


def _pin_init(counter, lock) -> None:
    with lock:
        cpu = int(counter.value) % 8
        counter.value += 1
    os.sched_setaffinity(0, {cpu})
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    os.environ["RAYON_NUM_THREADS"] = "1"
    os.environ["EQUAL_WALL_CPU"] = str(cpu)


def _cpu() -> int:
    raw = os.environ.get("EQUAL_WALL_CPU")
    if raw is not None:
        return int(raw)
    cpus = sorted(os.sched_getaffinity(0))
    return int(cpus[0]) if cpus else -1


def _blank(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.10g}"
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)


def _append(path: Path, fields: list[str], row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {key: _blank(row.get(key)) for key in fields}
    delay = 0.05
    for attempt in range(8):
        try:
            new = not path.is_file()
            with path.open("a", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
                if new:
                    writer.writeheader()
                writer.writerow(payload)
                handle.flush()
            return
        except OSError as exc:
            if attempt == 7 or exc.errno not in {11, 16}:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 2.0)


def _read_rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _done_keys(path: Path) -> set[tuple[str, str, str]]:
    return {(row["system"], row["code"], row["arm"] + ":" + row["index"]) for row in _read_rows(path)}


def _float(text: str) -> float | None:
    if text is None or text == "":
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    return value


def _int(text: str) -> int | None:
    if text is None or text == "":
        return None
    return int(float(text))


def wilson(successes: int, n: int) -> tuple[float | None, float | None]:
    if n <= 0:
        return None, None
    p = successes / n
    z2 = Z95 * Z95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = Z95 * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def hardware() -> dict:
    info = {}
    block = Path("/proc/cpuinfo").read_text(encoding="utf-8").split("\n\n", 1)[0]
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        info[key.strip()] = value.strip()
    flags = info.get("flags", "").split()
    keep = [name for name in ("avx", "avx2", "avx512f", "hypervisor") if name in flags]
    return {
        "vendor_id": info.get("vendor_id", ""),
        "cpu_family": info.get("cpu family", ""),
        "model": info.get("model", ""),
        "model_name": info.get("model name", ""),
        "stepping": info.get("stepping", ""),
        "microcode": info.get("microcode", ""),
        "cpu_mhz": info.get("cpu MHz", ""),
        "cache_size": info.get("cache size", ""),
        "bogomips": info.get("bogomips", ""),
        "cpu_cores": info.get("cpu cores", ""),
        "processor_flags": " ".join(keep),
        "sockets": 1,
        "threads_per_core": 1,
        "hypervisor": "KVM",
        "pinning": "os.sched_setaffinity to one CPU id in 0-7",
        "threads": "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1",
    }


def _problem(system: str) -> dict:
    from optbench.problems import load_problem

    return load_problem(ROOT / "problems" / f"{PROBLEM_ID[system]}.toml")


def _template(name: str) -> dict:
    from optbench.campaign import load_template

    return load_template(ROOT, name)


def _reference(system: str) -> float:
    problem = _problem(system)
    return float(problem["reference"]["energy"])


def _gofee_geometries(system: str) -> list[tuple[str, object]]:
    from optbench.runners.agox_go import _load_geometries

    work = WORK / "geometries" / system
    return _load_geometries(ROOT, _problem(system), None, work)


def _gmin_geometries(system: str):
    from optbench.runners.gmin_go import load_geometries

    return load_geometries(ROOT, _problem(system), WORK / "geometries", center=True)


def gmin_jobs(system: str, limit: int) -> list[dict]:
    import numpy as np
    from optbench.runners.gmin_go import _section, lennard_jones_compiled, reference_evaluation

    template = _template(f"gmin/{system}-bh")
    section = _section(template)
    loaded = _gmin_geometries(system)
    if limit > 0:
        loaded = loaded[:limit]
    natoms = int(loaded[0][1].shape[0])
    method_reference, _rms = reference_evaluation(ROOT, natoms)
    lennard_jones_compiled(np.zeros((1, 3)))
    cap = int(template["failure_cap"])
    reference = _reference(system)
    jobs = []
    for index, (name, pos) in enumerate(loaded):
        jobs.append(
            {
                "system": system,
                "code": "GMIN",
                "arm": "bh",
                "index": index,
                "start": str(name),
                "seed": int(section["seed"]) + index,
                "reference_energy": reference,
                "method_reference": float(method_reference),
                "cap": cap,
                "budget": "",
                "job": {
                    "index": index,
                    "start": str(name),
                    "coords": pos.tolist(),
                    "work": str(WORK / "gmin" / system / f"{index:04d}"),
                    "binary": str(GMIN_BINARY),
                    "replicas": 1,
                    "cap": cap,
                    "sloppyconv": float(section["sloppyconv"]),
                    "reference": float(method_reference),
                    "tolerance": float(section["ediff"]),
                    "rule_stated": True,
                    "resume": False,
                    "timeout": 3600.0,
                    "pttmin": float(section["pttmin"]),
                    "pttmax": float(section["pttmax"]),
                    "exchprob": float(section["exchprob"]),
                    "temperature": float(section["temperature"]),
                    "step": float(section["step"]),
                    "astep": float(section["astep"]),
                    "tightconv": float(section["tightconv"]),
                    "ediff": float(section["ediff"]),
                    "maxit": int(section["maxit"]),
                    "maxit2": int(section["maxit2"]),
                    "radius": float(section["radius"]),
                    "steps": int(section["steps"]),
                    "seed": int(section["seed"]) + index,
                    "save": int(section.get("save") or 2),
                    "tfac": section.get("tfac"),
                    "emit_seed": True,
                    "fixboth": False,
                    "permdist": None,
                    "newrestart": None,
                    "sort": False,
                    "symmetrise": "",
                    "avoid": "",
                    "symmetrisecsm": "",
                },
            }
        )
    return jobs


def gmin_worker(spec: dict) -> dict:
    os.environ["OPTBENCH_GMIN"] = str(GMIN_BINARY)
    from optbench.runners.gmin_go import run_one

    started = time.perf_counter()
    error = ""
    record = {}
    try:
        record = run_one(spec["job"])
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    wall = time.perf_counter() - started
    energy = record.get("energy")
    reference = float(spec["reference_energy"])
    finite = isinstance(energy, (int, float)) and math.isfinite(float(energy))
    gap = None if not finite else float(energy) - reference
    success = bool(finite and float(energy) <= reference + WINDOW)
    if record.get("error"):
        error = str(record.get("error"))
    return {
        "system": spec["system"],
        "code": "GMIN",
        "arm": "bh",
        "index": spec["index"],
        "start": spec["start"],
        "seed": spec["seed"],
        "wall_s": wall,
        "force_calls": record.get("force_calls"),
        "energy_calls": "",
        "gradient_calls": "",
        "success": success,
        "energy": None if not finite else float(energy),
        "gap": gap,
        "reference_energy": reference,
        "method_reference": spec["method_reference"],
        "method_success": record.get("success"),
        "budget": "",
        "cap": spec["cap"],
        "cpu": _cpu(),
        "gate_wall_s": "",
        "error": error,
    }


def anneal_jobs(system: str, arm: str, limit: int) -> list[dict]:
    loaded = _gofee_geometries(system)
    if limit > 0:
        loaded = loaded[:limit]
    reference = _reference(system)
    natoms = int(len(loaded[0][1]))
    jobs = []
    for index, (name, pos) in enumerate(loaded):
        jobs.append(
            {
                "system": system,
                "code": "anneal",
                "arm": arm,
                "index": index,
                "start": str(name),
                "seed": index,
                "reference_energy": reference,
                "n": natoms,
                "coords": pos.reshape(-1).tolist(),
                "budget": ANNEAL_BUDGET,
            }
        )
    return jobs


def anneal_worker(spec: dict) -> dict:
    import numpy as np
    from anneal import cluster_search
    from optbench.potentials import lennard_jones

    reference = float(spec["reference_energy"])
    target = reference + WINDOW
    counts = {"energy": 0, "gradient": 0}
    hit = {"wall": None}
    started = time.perf_counter()

    def energy_fn(x):
        counts["energy"] += 1
        pos = np.asarray(x, dtype=np.float64).reshape(-1, 3)
        value, _gradient = lennard_jones(pos)
        if hit["wall"] is None and float(value) <= target:
            hit["wall"] = time.perf_counter() - started
        return float(value)

    def gradient_fn(x):
        counts["gradient"] += 1
        pos = np.asarray(x, dtype=np.float64).reshape(-1, 3)
        _value, gradient = lennard_jones(pos)
        return np.ascontiguousarray(gradient.reshape(-1))

    error = ""
    out = None
    try:
        kwargs = {
            "seed": int(spec["seed"]),
            "recommended": spec["arm"] == "recommended",
            "communicating": spec["arm"] == "communicating",
            "start": np.asarray(spec["coords"], dtype=np.float64),
        }
        out = cluster_search(
            energy_fn,
            gradient_fn,
            int(spec["n"]),
            int(spec["budget"]),
            **kwargs,
        )
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    wall = time.perf_counter() - started
    energy = None if out is None else out.get("best_energy")
    finite = isinstance(energy, (int, float)) and math.isfinite(float(energy))
    gap = None if not finite else float(energy) - reference
    return {
        "system": spec["system"],
        "code": "anneal",
        "arm": spec["arm"],
        "index": spec["index"],
        "start": spec["start"],
        "seed": spec["seed"],
        "wall_s": wall,
        "force_calls": counts["gradient"],
        "energy_calls": counts["energy"],
        "gradient_calls": counts["gradient"],
        "success": bool(finite and float(energy) <= reference + WINDOW),
        "energy": None if not finite else float(energy),
        "gap": gap,
        "reference_energy": reference,
        "method_reference": reference,
        "method_success": bool(finite and float(energy) <= reference + WINDOW),
        "budget": spec["budget"],
        "cap": "",
        "cpu": _cpu(),
        "gate_wall_s": "" if hit["wall"] is None else hit["wall"],
        "error": error,
    }


def _install_gofee_patches() -> None:
    if PATCHED["done"]:
        return
    import optbench.runners.agox_go as agox_go
    from agox.models.GPR.GPR import GPR

    original_lj = agox_go.lennard_jones

    def timed_lj(coords):
        t0 = time.perf_counter()
        try:
            return original_lj(coords)
        finally:
            CLOCK["potential"] += time.perf_counter() - t0

    agox_go.lennard_jones = timed_lj

    def check_deadline():
        if time.perf_counter() >= DEADLINE["t"]:
            raise WallStop()

    original_train = GPR.train

    def train(self, *args, **kwargs):
        check_deadline()
        t0 = time.perf_counter()
        p0 = CLOCK["potential"]
        try:
            return original_train(self, *args, **kwargs)
        finally:
            CLOCK["gp"] += (time.perf_counter() - t0) - (CLOCK["potential"] - p0)

    GPR.train = train
    original_lml = GPR._log_marginal_likelihood
    original_grad = GPR._log_marginal_likelihood_gradient

    def lml(self, theta):
        check_deadline()
        return original_lml(self, theta)

    def lml_grad(self, theta):
        check_deadline()
        return original_grad(self, theta)

    GPR._log_marginal_likelihood = lml
    GPR._log_marginal_likelihood_gradient = lml_grad

    original_new = agox_go.FastLBFGS.__new__

    def new(cls, *args, **kwargs):
        obj = original_new(cls, *args, **kwargs)
        original_run = obj.run

        def run(*run_args, **run_kwargs):
            check_deadline()
            t0 = time.perf_counter()
            p0 = CLOCK["potential"]
            g0 = CLOCK["gp"]
            try:
                return original_run(*run_args, **run_kwargs)
            finally:
                CLOCK["relax"] += (time.perf_counter() - t0) - (CLOCK["potential"] - p0) - (CLOCK["gp"] - g0)

        obj.run = run
        return obj

    agox_go.FastLBFGS.__new__ = new
    PATCHED["done"] = True


def gofee_worker(spec: dict) -> dict:
    import numpy as np

    _install_gofee_patches()
    import optbench.runners.agox_go as agox_go
    from ase import Atoms
    from optbench.counter import attach_ase_counter
    from optbench.runners.agox_go import (
        HarnessCounter,
        _build_search,
        _finite,
        _place,
        _quench,
        _restore_last,
        _seed_candidate,
    )

    for key in CLOCK:
        CLOCK[key] = 0.0
    wall_budget = float(spec["wall_budget_s"])
    started = time.perf_counter()
    DEADLINE["t"] = started + wall_budget
    reference = float(spec["reference_energy"])
    target = reference + WINDOW
    work = Path(spec["work"])
    work.mkdir(parents=True, exist_ok=True)
    error = ""
    iterations = 0
    best = math.inf
    counter = None
    previous = Path.cwd()
    log_handle = None
    redirect = None

    def consider(energy) -> None:
        nonlocal best
        if _finite(energy) and float(energy) < best:
            best = float(energy)

    try:
        os.chdir(work)
        log_handle = (work / "search.log").open("w", encoding="utf-8")
        redirect = contextlib.ExitStack()
        redirect.enter_context(contextlib.redirect_stdout(log_handle))
        redirect.enter_context(contextlib.redirect_stderr(log_handle))
        import matplotlib

        matplotlib.use("Agg", force=True)
        from agox.databases import Database
        from agox.environments import Environment
        from agox.main.state import State

        coords = np.asarray(spec["coords"], dtype=np.float64)
        settings = spec["settings"]
        pos, cell_side, side, corner = _place(coords, float(settings["cell"]), float(settings["confinement"]))
        n_atoms = int(pos.shape[0])
        template = Atoms(cell=np.eye(3) * cell_side, pbc=False)
        environment = Environment(
            template=template,
            symbols=f"N{n_atoms}",
            confinement_cell=np.eye(3) * side,
            confinement_corner=np.array([corner, corner, corner]),
            print_report=False,
        )
        atoms = Atoms(f"N{n_atoms}", positions=pos, cell=template.cell, pbc=False)
        atoms.set_constraint(environment.get_box_constraint())
        counter = HarnessCounter(cache=False, cap=10**12)
        atoms.calc = attach_ase_counter(agox_go.LennardJones(), counter=counter)
        wrapped = atoms.calc.calculate

        def calculate(*args, **kwargs):
            if time.perf_counter() >= DEADLINE["t"]:
                raise WallStop()
            return wrapped(*args, **kwargs)

        atoms.calc.calculate = calculate
        try:
            quenched = _quench(atoms, float(settings["fmax"]), int(settings["max_steps"]))
        except WallStop:
            quenched = getattr(atoms.calc, "last_energy", None)
            consider(quenched)
            raise
        consider(quenched)
        hit = _finite(best) and best <= target
        if not hit and _finite(best):
            seed_candidate = _seed_candidate(environment, atoms)
            database = Database(filename=str(work / "candidates.db"), order=5, initialize=True)
            database.store_candidate(seed_candidate)
            search = _build_search(
                "gofee",
                environment,
                atoms.calc,
                database,
                seed_candidate,
                settings,
                int(spec["seed"]),
            )
            state = State()
            idle = 0
            while not state.get_convergence_status() and iterations < 1_000_000:
                if time.perf_counter() >= DEADLINE["t"]:
                    raise WallStop()
                before = counter.calls
                try:
                    search.dispatch_to_observers(state=state)
                except WallStop:
                    raise
                except Exception as exc:
                    _restore_last(atoms)
                    if "force-call cap" in str(exc):
                        break
                    raise
                iterations += 1
                for energy in list(getattr(database, "candidate_energies", []) or []):
                    consider(energy)
                if _finite(best) and best <= target:
                    break
                if counter.calls == before:
                    idle += 1
                    if idle >= 5:
                        error = "search made no force calls"
                        break
                else:
                    idle = 0
                state.clear()
                state.advance_iteration_counter()
    except WallStop:
        pass
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        with (work / "error.txt").open("a", encoding="utf-8") as handle:
            handle.write(traceback.format_exc())
    finally:
        if redirect is not None:
            redirect.close()
        if log_handle is not None:
            log_handle.close()
        os.chdir(previous)

    wall = time.perf_counter() - started
    calls = 0 if counter is None else int(counter.calls)
    finite = _finite(best)
    success = bool(finite and best <= target and not error)
    gp = CLOCK["gp"]
    relax = CLOCK["relax"]
    potential = CLOCK["potential"]
    other = wall - gp - relax - potential
    return {
        "system": spec["system"],
        "index": spec["index"],
        "start": spec["start"],
        "seed": spec["seed"],
        "wall_budget_s": wall_budget,
        "wall_s": wall,
        "success": success,
        "energy": None if not finite else float(best),
        "gap": None if not finite else float(best) - reference,
        "reference_energy": reference,
        "force_calls": calls,
        "iterations": iterations,
        "gp_fit_s": gp,
        "relax_s": relax,
        "potential_s": potential,
        "other_s": other,
        "cpu": _cpu(),
        "error": error,
    }


def gofee_jobs(system: str, wall_budget: float, limit: int) -> list[dict]:
    template = _template(f"agox/{system}-gofee")
    from optbench.runners.agox_go import _section

    settings = _section(template)
    settings.pop("method", None)
    loaded = _gofee_geometries(system)
    if limit > 0:
        loaded = loaded[:limit]
    reference = _reference(system)
    seed_base = int(settings.get("seed_base") or 314159)
    jobs = []
    for index, (name, pos) in enumerate(loaded):
        jobs.append(
            {
                "system": system,
                "index": index,
                "start": str(name),
                "seed": seed_base + index,
                "reference_energy": reference,
                "wall_budget_s": float(wall_budget),
                "coords": pos.tolist(),
                "settings": {key: value for key, value in settings.items()},
                "work": str(WORK / "gofee" / system / f"{index:04d}-{name}"),
            }
        )
    return jobs


def _pool(jobs: list[dict], fn, path: Path, fields: list[str], key_fn) -> None:
    import multiprocessing as mp

    done = set()
    for row in _read_rows(path):
        done.add(key_fn(row))
    pending = [job for job in jobs if key_fn(job) not in done]
    if not pending:
        print(f"{path.name} already has {len(done)} rows", flush=True)
        return
    ctx = mp.get_context("spawn")
    counter = ctx.Value("i", 0)
    lock = ctx.Lock()
    workers = min(8, len(pending))
    print(f"{path.name} pending {len(pending)} workers {workers}", flush=True)
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=ctx,
        initializer=_pin_init,
        initargs=(counter, lock),
    ) as pool:
        futures = [pool.submit(fn, job) for job in pending]
        total = len(futures)
        for done_n, future in enumerate(as_completed(futures), 1):
            row = future.result()
            _append(path, fields, row)
            print(
                f"{path.name} {done_n}/{total} {row.get('system')} {row.get('code', 'gofee')} "
                f"{row.get('arm', '')} {row.get('index')} wall={row.get('wall_s')} "
                f"success={row.get('success')} err={row.get('error', '')}",
                flush=True,
            )


def competitor_key(row: dict) -> tuple:
    return (str(row["system"]), str(row.get("code", "")), str(row.get("arm", "")), str(row["index"]))


def gofee_key(row: dict) -> tuple:
    return (str(row["system"]), str(row["index"]))


def write_hardware(dest: Path) -> None:
    payload = hardware()
    payload["gmin_binary"] = str(GMIN_BINARY)
    payload["gmin_tarball"] = str(TARBALL)
    payload["gmin_tarball_sha256"] = TARBALL_SHA256
    payload["gmin_svnrev"] = SVNREV
    payload["gmin_fetch"] = "https://www-wales.ch.cam.ac.uk/svn.tar.bz2 on 2026-10-26"
    payload["optbench_pin_sha256"] = PIN_SHA256
    payload["optbench_pin_svnrev"] = PIN_SVNREV
    payload["anneal"] = "0.11.1"
    payload["anneal_budget"] = ANNEAL_BUDGET
    payload["anneal_budget_source"] = "examples/lj_cluster_search.rs default budget argument 400000"
    (dest / "hardware.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_competitors(dest: Path, systems: list[str], codes: set[str], limit: int) -> None:
    if not GMIN_BINARY.is_file():
        raise SystemExit(f"missing GMIN binary {GMIN_BINARY}")
    path = dest / "competitors.csv"
    jobs: list[dict] = []
    if "gmin" in codes:
        for system in systems:
            jobs.extend(gmin_jobs(system, limit))
        _pool(jobs, gmin_worker, path, COMPETITOR_FIELDS, competitor_key)
        jobs = []
    if "anneal" in codes:
        for system in systems:
            for arm in ANNEAL_ARMS:
                jobs.extend(anneal_jobs(system, arm, limit))
        _pool(jobs, anneal_worker, path, COMPETITOR_FIELDS, competitor_key)
    if limit <= 0:
        write_budgets(dest)


def _median_wall(rows: list[dict]) -> float | None:
    clean = []
    for row in rows:
        if row.get("error"):
            continue
        value = _float(row["wall_s"])
        if value is not None:
            clean.append(value)
    if not clean:
        return None
    return float(statistics.median(clean))


def write_budgets(dest: Path) -> dict:
    rows = _read_rows(dest / "competitors.csv")
    budgets = {}
    for system, n in NSTART.items():
        gmin = [row for row in rows if row["system"] == system and row["code"] == "GMIN" and row["arm"] == "bh"]
        if len(gmin) != n:
            continue
        arm_medians = {}
        ready = True
        for arm in ANNEAL_ARMS:
            arm_rows = [row for row in rows if row["system"] == system and row["code"] == "anneal" and row["arm"] == arm]
            if len(arm_rows) != n:
                ready = False
                break
            arm_medians[arm] = _median_wall(arm_rows)
        if not ready or any(value is None for value in arm_medians.values()):
            continue
        best_arm = min(arm_medians, key=lambda name: arm_medians[name])
        gmin_median = _median_wall(gmin)
        if gmin_median is None:
            continue
        choice = "GMIN" if gmin_median <= arm_medians[best_arm] else "anneal"
        budgets[system] = {
            "n": n,
            "gmin_arm": "bh",
            "gmin_median_wall_s": gmin_median,
            "anneal_medians_s": arm_medians,
            "anneal_best_arm": best_arm,
            "anneal_best_median_wall_s": arm_medians[best_arm],
            "wall_budget_s": min(gmin_median, arm_medians[best_arm]),
            "source": choice,
        }
    (dest / "budgets.json").write_text(json.dumps(budgets, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return budgets


def run_gofee(dest: Path, systems: list[str], limit: int, wall_override: float | None) -> None:
    budgets = {}
    path = dest / "budgets.json"
    if path.is_file():
        budgets = json.loads(path.read_text(encoding="utf-8"))
    jobs = []
    for system in systems:
        if wall_override is not None:
            wall = wall_override
        else:
            if system not in budgets:
                raise SystemExit(f"no wall budget for {system}")
            wall = float(budgets[system]["wall_budget_s"])
        jobs.extend(gofee_jobs(system, wall, limit))
    _pool(jobs, gofee_worker, dest / "gofee.csv", GOFEE_FIELDS, gofee_key)


def run_ga(dest: Path) -> None:
    path = dest / "ga.csv"
    if path.is_file():
        path.unlink()
    for system, cap in (("lj38", 2_000_000), ("lj75", 1_000_000)):
        reference = _reference(system)
        checkpoint = Path(f"/tmp/optbench-agox/checkpoints/agox-22d94a6-{system}-ga-campaign.starts.jsonl")
        stored = {}
        if checkpoint.is_file():
            for line in checkpoint.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                stored[str(row["start"])] = row
        root = Path(f"/tmp/optbench-agox/agox-{system}-ga")
        dirs = sorted(path for path in root.iterdir() if path.is_dir()) if root.is_dir() else []
        seen = set()
        for directory in dirs:
            name = directory.name
            index_text, _, start = name.partition("-")
            if not index_text.isdigit() or not start:
                continue
            seen.add(start)
            status = directory / "status.txt"
            wall = None
            if status.is_file():
                last = ""
                for line in status.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.strip():
                        last = line
                marker = "elapsed "
                if marker in last:
                    wall = _float(last.rsplit(marker, 1)[1].split()[0])
            record = stored.get(start)
            energy = None if record is None else record.get("lowest_energy")
            finite = isinstance(energy, (int, float)) and math.isfinite(float(energy))
            _append(
                path,
                GA_FIELDS,
                {
                    "system": system,
                    "index": int(index_text),
                    "start": start,
                    "seed": None if record is None else record.get("seed"),
                    "stored": record is not None,
                    "success": None if record is None else bool(record.get("success")),
                    "force_calls": None if record is None else record.get("force_calls"),
                    "energy": None if not finite else float(energy),
                    "gap": None if not finite else float(energy) - reference,
                    "reference_energy": reference,
                    "cap": cap,
                    "wall_s": wall,
                    "wall_source": "status.txt elapsed" if wall is not None else "",
                },
            )
        for start, record in stored.items():
            if start in seen:
                continue
            energy = record.get("lowest_energy")
            finite = isinstance(energy, (int, float)) and math.isfinite(float(energy))
            _append(
                path,
                GA_FIELDS,
                {
                    "system": system,
                    "index": "",
                    "start": start,
                    "seed": record.get("seed"),
                    "stored": True,
                    "success": bool(record.get("success")),
                    "force_calls": record.get("force_calls"),
                    "energy": None if not finite else float(energy),
                    "gap": None if not finite else float(energy) - reference,
                    "reference_energy": reference,
                    "cap": cap,
                    "wall_s": "",
                    "wall_source": "",
                },
            )


def _fmt(value, digits=6) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def _success_count(rows: list[dict]) -> int:
    return sum(1 for row in rows if row.get("success") in {"1", "True", "true"})


def write_report(dest: Path) -> None:
    hw = json.loads((dest / "hardware.json").read_text(encoding="utf-8"))
    budgets = json.loads((dest / "budgets.json").read_text(encoding="utf-8")) if (dest / "budgets.json").is_file() else {}
    competitors = _read_rows(dest / "competitors.csv")
    gofee = _read_rows(dest / "gofee.csv")
    ga = _read_rows(dest / "ga.csv") if (dest / "ga.csv").is_file() else []
    lines = []
    lines.append("# GOFEE at equal wall time")
    lines.append("")
    lines.append(
        f"Hardware: {hw['model_name']}, family {hw['cpu_family']}, model {hw['model']}, "
        f"stepping {hw['stepping']}, {hw['cpu_mhz']} MHz, {hw['cpu_cores']} cores, "
        f"{hw['threads_per_core']} thread per core, cache {hw['cache_size']}, "
        f"hypervisor {hw['hypervisor']}. Each measured process was pinned to one CPU "
        f"in 0-7 with {hw['threads']}. Up to eight processes ran at once, one on each CPU."
    )
    lines.append("")
    lines.append(
        f"GMIN serial basin-hopping, one replica, was built from the tarball fetched "
        f"from https://www-wales.ch.cam.ac.uk/svn.tar.bz2 on 2026-10-26, sha256 {hw['gmin_tarball_sha256']}, "
        f"SVNREV {hw['gmin_svnrev']}. The optbench pin is sha256 {hw['optbench_pin_sha256']}, "
        f"SVNREV {hw['optbench_pin_svnrev']}. Seeds are 20261018 plus the start index. "
        f"A start stops on TARGET or at the template cap, 2000000 on LJ38 and 1000000 on LJ75."
    )
    lines.append("")
    lines.append(
        "Anneal 0.11.1 `cluster_search` arms are `recommended` and `communicating`. "
        "The budget argument is 400000, the default budget of `examples/lj_cluster_search` "
        "when that argument is omitted. The call returns after the budget is spent. "
        "The seed is the start index. The start coordinates are the archived geometry."
    )
    lines.append("")
    lines.append(
        "The global minima are the problem reference energies, LJ38 -173.928427 and "
        "LJ75 -397.492331. Success is energy at or below that reference plus 0.001. "
        "The gap is energy minus the reference. GOFEE seeds are 314159 plus the start index. "
        "The GOFEE per-start stop is the wall budget below. The GA rows are the stored "
        "search, with elapsed taken from each start's status.txt."
    )
    lines.append("")
    lines.append(
        "| system | row | n | successes | Wilson 95% low | Wilson 95% high | median wall s | median force calls | median gap |"
    )
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    def add_row(system: str, label: str, subset: list[dict], wall_key="wall_s", call_key="force_calls") -> None:
        n = len(subset)
        k = _success_count(subset)
        low, high = wilson(k, n)
        walls = [value for value in (_float(row[wall_key]) for row in subset) if value is not None]
        calls = [value for value in (_float(row[call_key]) for row in subset) if value is not None]
        gaps = []
        for row in subset:
            if row.get("success") not in {"1", "True", "true"}:
                gap = _float(row.get("gap"))
                if gap is not None:
                    gaps.append(gap)
            else:
                gap = _float(row.get("gap"))
                if gap is not None:
                    gaps.append(gap)
        lines.append(
            "| {system} | {label} | {n} | {k} | {low} | {high} | {wall} | {calls} | {gap} |".format(
                system=system,
                label=label,
                n=n,
                k=k,
                low=_fmt(low, 4),
                high=_fmt(high, 4),
                wall=_fmt(statistics.median(walls) if walls else None, 6),
                calls=_fmt(statistics.median(calls) if calls else None, 6),
                gap=_fmt(statistics.median(gaps) if gaps else None, 6),
            )
        )

    for system in ("lj38", "lj75"):
        add_row(system, "GMIN bh", [row for row in competitors if row["system"] == system and row["code"] == "GMIN"])
        for arm in ANNEAL_ARMS:
            add_row(
                system,
                f"anneal {arm}",
                [row for row in competitors if row["system"] == system and row["code"] == "anneal" and row["arm"] == arm],
            )
        budget = budgets.get(system, {})
        label = "GOFEE"
        if budget:
            label = f"GOFEE wall { _fmt(budget.get('wall_budget_s'), 6) } s ({budget.get('source')})"
        add_row(system, label, [row for row in gofee if row["system"] == system])
        ga_rows = [row for row in ga if row["system"] == system and row.get("stored") in {"1", "True", "true"}]
        add_row(system, "GA stored", ga_rows)
    lines.append("")
    lines.append(
        "Per-start GOFEE rows are in `gofee.csv`: success, energy, gap, force calls, "
        "and seconds in GP fitting, relaxation, and the potential. Competitor rows are "
        "in `competitors.csv`. GA rows are in `ga.csv`."
    )
    lines.append("")
    shares = []
    for system in ("lj38", "lj75"):
        subset = [row for row in gofee if row["system"] == system]
        wall = sum(_float(row["wall_s"]) or 0.0 for row in subset)
        if wall <= 0:
            continue
        gp = sum(_float(row["gp_fit_s"]) or 0.0 for row in subset) / wall
        relax = sum(_float(row["relax_s"]) or 0.0 for row in subset) / wall
        potential = sum(_float(row["potential_s"]) or 0.0 for row in subset) / wall
        other = sum(_float(row["other_s"]) or 0.0 for row in subset) / wall
        shares.append(
            f"on {system.upper()} GP fitting was {gp:.3f} of summed wall, relaxation {relax:.3f}, "
            f"the potential {potential:.3f}, and the rest {other:.3f}"
        )
    if shares:
        sentence = "Across GOFEE starts, " + ", and ".join(shares) + "."
        lines.append(sentence)
        lines.append("")
    (dest / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def write_sums(dest: Path) -> None:
    import hashlib

    lines = []
    for path in sorted(dest.iterdir()):
        if not path.is_file() or path.name == "SHA256SUMS":
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    (dest / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("competitors", "gofee", "ga", "report", "hardware"))
    parser.add_argument("--dest", type=Path, default=HANDOFF)
    parser.add_argument("--system", default="lj38,lj75")
    parser.add_argument("--codes", default="gmin,anneal")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--wall", type=float, default=None)
    args = parser.parse_args(argv)
    dest = args.dest
    dest.mkdir(parents=True, exist_ok=True)
    systems = [item for item in args.system.split(",") if item]
    if args.stage == "hardware":
        write_hardware(dest)
        return
    if args.stage == "competitors":
        write_hardware(dest)
        run_competitors(dest, systems, {item for item in args.codes.split(",") if item}, args.limit)
        return
    if args.stage == "gofee":
        run_gofee(dest, systems, args.limit, args.wall)
        return
    if args.stage == "ga":
        run_ga(dest)
        return
    write_hardware(dest)
    write_budgets(dest)
    write_report(dest)
    write_sums(dest)


if __name__ == "__main__":
    main(sys.argv[1:])
