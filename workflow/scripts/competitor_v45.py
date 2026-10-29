#!/usr/bin/env python3
"""One v4.5 competitor seed on a Lennard-Jones cluster.

GMIN is the OptBench 2014 binary and the published data file for that size.
ase_mh is ASE MinimaHopping on a 12-6 calculator in the same reduced units
as the Cambridge cluster energies. agox is an AGOX basin-hopping search on
that calculator. The force-call cap is the paper cap. A miss charges the
cap. calls_to_hit is empty on a miss.

The runner prints one JSON object. It does not invent a hit.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOL = 0.001
GMIN = ROOT / "results" / "bin" / "GMIN"


def random_cluster(n: int, seed: int, minimum: float = 0.85) -> np.ndarray:
    """Deterministic non-overlapping start. The seed is the paper seed."""
    rng = np.random.default_rng(seed)
    radius = 0.7 * n ** (1.0 / 3.0) + 0.5
    placed: list[np.ndarray] = []
    draws = 0
    while len(placed) < n:
        draws += 1
        if draws > 100000:
            raise SystemExit(f"could not place {n} atoms at separation {minimum}")
        direction = rng.normal(size=3)
        direction /= np.linalg.norm(direction)
        point = direction * radius * (rng.random() ** (1.0 / 3.0))
        if all(float(np.linalg.norm(point - other)) >= minimum for other in placed):
            placed.append(point)
    return np.vstack(placed)


def lennard_jones(positions: np.ndarray) -> tuple[float, np.ndarray]:
    """Standard 12-6 pair potential, epsilon = sigma = 1, no cutoff."""
    delta = positions[:, None, :] - positions[None, :, :]
    distance = np.linalg.norm(delta, axis=2)
    np.fill_diagonal(distance, np.inf)
    inverse = 1.0 / distance
    inverse6 = inverse**6
    inverse12 = inverse6**2
    energy = 2.0 * float(np.sum(inverse12 - inverse6))
    # d(4*(r^-12 - r^-6))/dr = 4*(-12 r^-13 + 6 r^-7) = 24 r^-7 (1 - 2 r^-6)
    # The sum above used 2*sum_ij including both orders, which is 4*sum_i<j.
    grad_scale = 24.0 * inverse**8 * (1.0 - 2.0 * inverse6)
    np.fill_diagonal(grad_scale, 0.0)
    forces = -np.sum(grad_scale[:, :, None] * delta, axis=1)
    return energy, forces


class BudgetExhausted(Exception):
    pass


class HitReached(Exception):
    pass


class LennardJones:
    """Counts one force evaluation per calculate()."""

    def __init__(self, cap: int, reference: float):
        self.cap = cap
        self.reference = reference
        self.calls = 0
        self.best = float("inf")
        self.calls_to_hit: int | None = None
        self.results: dict = {}

    def calculate(self, positions: np.ndarray) -> tuple[float, np.ndarray]:
        if self.calls >= self.cap:
            raise BudgetExhausted
        energy, forces = lennard_jones(np.asarray(positions, dtype=float))
        self.calls += 1
        if energy < self.best:
            self.best = energy
        if self.calls_to_hit is None and energy <= self.reference + TOL:
            self.calls_to_hit = self.calls
            self.results = {"energy": energy, "forces": forces}
            raise HitReached
        self.results = {"energy": energy, "forces": forces}
        return energy, forces


def _ase_calculator(counter: LennardJones):
    from ase.calculators.calculator import Calculator, all_changes

    class _Wrap(Calculator):
        implemented_properties = ["energy", "forces"]

        def calculate(self, atoms=None, properties=None, system_changes=all_changes):
            Calculator.calculate(self, atoms, properties, system_changes)
            energy, forces = counter.calculate(atoms.get_positions())
            self.results = {"energy": energy, "forces": forces}

    return _Wrap()


def run_ase_mh(n: int, seed: int, budget: int, reference: float) -> dict:
    from ase import Atoms
    from ase.optimize.minimahopping import MinimaHopping

    counter = LennardJones(budget, reference)
    atoms = Atoms(numbers=[1] * n, positions=random_cluster(n, seed))
    atoms.set_masses([1.0] * n)
    atoms.calc = _ase_calculator(counter)
    log_path = ROOT / "results" / "raw" / "competitors" / "ase_mh" / f"{seed}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if log_path.exists():
        log_path.unlink()
    hop = MinimaHopping(atoms, T0=0.8, Ediff0=0.5, fmax=0.01, logfile=str(log_path))
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            hop(totalsteps=budget)
    except (BudgetExhausted, HitReached):
        pass
    wall = time.perf_counter() - started
    return _row("ase_mh", seed, n, budget, reference, counter, wall)


def _enable_agox() -> None:
    """ASE 3.29 keeps IndexedConstraint off the package export AGOX imports."""
    import ase.constraints as constraints
    from ase.constraints.constraint import IndexedConstraint, slice2enlist

    constraints.IndexedConstraint = IndexedConstraint
    constraints.slice2enlist = slice2enlist


def run_agox(n: int, seed: int, budget: int, reference: float) -> dict:
    _enable_agox()
    from agox.algorithms import BasinHopping, BasinHoppingConfig
    from agox.algorithms.config import ProblemConfig, RunConfig
    from ase import Atoms

    counter = LennardJones(budget, reference)
    work = ROOT / "results" / "raw" / "competitors" / "agox" / str(seed)
    work.mkdir(parents=True, exist_ok=True)
    template = Atoms(cell=[40.0, 40.0, 40.0], pbc=False)
    problem = ProblemConfig(
        template=template,
        symbols=f"H{n}",
        calculator=_ase_calculator(counter),
        confinement_cell=np.eye(3) * (2.0 * n ** (1.0 / 3.0)),
        confinement_corner=np.zeros(3),
    )
    run = RunConfig(seed=seed, path=work, cpu_count=1, ray_tmp_dir=work)
    search = BasinHopping(BasinHoppingConfig(), problem, run)
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            search.run(budget)
    except (BudgetExhausted, HitReached):
        pass
    wall = time.perf_counter() - started
    if counter.calls == 0:
        raise SystemExit("AGOX returned without a force evaluation")
    return _row("agox", seed, n, budget, reference, counter, wall)


def _row(method: str, seed: int, n: int, budget: int, reference: float, counter: LennardJones, wall: float) -> dict:
    hit = counter.calls_to_hit is not None
    return {
        "best_energy": None if counter.best == float("inf") else f"{counter.best:.6f}",
        "budget": budget,
        "calls_to_hit": counter.calls_to_hit,
        "force_count": counter.calls_to_hit if hit else counter.calls,
        "hit": hit,
        "method": method,
        "n": n,
        "reference": reference,
        "seed": seed,
        "wall_seconds": f"{wall:.6f}",
    }


def run_gmin(n: int, seed: int, budget: int, reference: float, datafile: str, tag: str) -> dict:
    if not GMIN.is_file():
        raise SystemExit("GMIN binary is missing")
    data = Path(datafile)
    if not data.is_file():
        raise SystemExit(f"GMIN data file is missing: {datafile}")
    text = data.read_text(encoding="utf-8")
    if f"MAX_NPCALL {budget}" not in text and f"MAX_NPCALL  {budget}" not in text:
        # The published files put the cap on its own line. Accept either spacing.
        if str(budget) not in text:
            raise SystemExit(f"{datafile} does not set the paper cap {budget}")
    work = ROOT / "results" / "raw" / "competitors" / "gmin" / tag / str(seed)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    (work / "data").write_text(text, encoding="utf-8")
    coords = random_cluster(n, seed)
    (work / "coords").write_text(
        "".join(f"{row[0]:.10f} {row[1]:.10f} {row[2]:.10f}\n" for row in coords),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    started = time.perf_counter()
    proc = subprocess.run(
        [str(GMIN)],
        cwd=work,
        env=env,
        stdout=(work / "stdout").open("w"),
        stderr=(work / "stderr").open("w"),
    )
    wall = time.perf_counter() - started
    output = (work / "output").read_text(errors="replace") if (work / "output").is_file() else ""
    hit_m = re.search(
        r"Target hit after\s+(\d+)\s+quenches\s+(\d+)\s+function calls\.\s+g?saveit> Energy=\s+([+-]?\d+\.\d+)",
        output,
    )
    final_m = re.search(r"Final Quench\s+\d+\s+energy=\s+([+-]?\d+\.\d+(?:[Ee][+-]?\d+)?)", output)
    calls_m = re.search(r"Number of potential calls\s+(\d+)", output)
    if hit_m:
        calls = int(hit_m.group(2))
        best = float(hit_m.group(3))
    else:
        calls = int(calls_m.group(1)) if calls_m else -1
        best = float(final_m.group(1)) if final_m else float("nan")
    hit = bool(best <= reference + TOL)
    if proc.returncode != 0 and not hit:
        raise SystemExit(f"GMIN exited {proc.returncode} without a hit")
    return {
        "best_energy": None if best != best else f"{best:.6f}",
        "budget": budget,
        "calls_to_hit": calls if hit and calls >= 0 else None,
        "force_count": calls if calls >= 0 else None,
        "hit": hit,
        "method": "gmin",
        "n": n,
        "reference": reference,
        "returncode": proc.returncode,
        "seed": seed,
        "wall_seconds": f"{wall:.6f}",
    }


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    method, system, seed_s, n_s, budget_s, reference_s, datafile, tag = args
    seed = int(seed_s)
    n = int(n_s)
    budget = int(budget_s)
    reference = float(reference_s)
    if method == "gmin":
        row = run_gmin(n, seed, budget, reference, datafile, tag)
    elif method == "ase_mh":
        row = run_ase_mh(n, seed, budget, reference)
    elif method == "agox":
        row = run_agox(n, seed, budget, reference)
    else:
        raise SystemExit(f"unknown method {method}")
    row["system"] = system
    print(json.dumps(row, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
