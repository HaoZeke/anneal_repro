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


def run_ase_mh(n: int, seed: int, budget: int, reference: float, system: str = "") -> dict:
    from ase import Atoms
    from ase.optimize.minimahopping import MinimaHopping

    counter = LennardJones(budget, reference)
    atoms = Atoms(numbers=[1] * n, positions=random_cluster(n, seed))
    atoms.set_masses([1.0] * n)
    atoms.calc = _ase_calculator(counter)
    label = system or str(n)
    work = ROOT / "results" / "raw" / "competitors" / "ase_mh" / label / str(seed)
    work.mkdir(parents=True, exist_ok=True)
    log_path = work / "hop.log"
    if log_path.exists():
        log_path.unlink()
    previous = os.getcwd()
    os.chdir(work)
    started = time.perf_counter()
    try:
        hop = MinimaHopping(atoms, T0=0.8, Ediff0=0.5, fmax=0.01, logfile=str(log_path))
        try:
            with contextlib.redirect_stdout(sys.stderr):
                hop(totalsteps=budget)
        except (BudgetExhausted, HitReached):
            pass
    finally:
        os.chdir(previous)
    wall = time.perf_counter() - started
    return _row("ase_mh", seed, n, budget, reference, counter, wall)


def _enable_agox() -> None:
    """ASE 3.29 keeps IndexedConstraint off the package export AGOX imports."""
    import ase.constraints as constraints
    from ase.constraints.constraint import IndexedConstraint, slice2enlist

    constraints.IndexedConstraint = IndexedConstraint
    constraints.slice2enlist = slice2enlist


def run_agox(n: int, seed: int, budget: int, reference: float, system: str = "") -> dict:
    _enable_agox()
    from agox.algorithms import BasinHopping, BasinHoppingConfig
    from agox.algorithms.config import ProblemConfig, RunConfig
    from ase import Atoms

    counter = LennardJones(budget, reference)
    label = system or str(n)
    work = ROOT / "results" / "raw" / "competitors" / "agox" / label / str(seed)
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


WATER_CELL_A = 40.0
PYSCF_VERSION = "2.14.0"
PET_MAD_VERSION = "1.4.4"
PET_MAD_CHECKPOINT = "1.0.2"
_ISOLATED_WATER = np.array(
    [
        [0.0, 0.0, 0.0],
        [0.7572, 0.5865, 0.0],
        [-0.7572, 0.5865, 0.0],
    ],
    dtype=float,
)


def _require_package(distribution: str, version: str) -> None:
    import importlib.metadata as metadata

    got = metadata.version(distribution)
    if got != version:
        raise SystemExit(f"{distribution} {got} is not the pinned {version}")


def water_start(seed: int) -> np.ndarray:
    """Six rigid monomers inside the 40 A cell. The seed is the paper seed."""
    rng = np.random.default_rng(seed)
    placed: list[np.ndarray] = []
    oxygens: list[np.ndarray] = []
    for _monomer in range(6):
        center = None
        for _draw in range(100000):
            trial = rng.uniform(-8.0, 8.0, size=3)
            if all(float(np.linalg.norm(trial - other)) >= 2.4 for other in oxygens):
                center = trial
                break
        if center is None:
            raise SystemExit(f"could not place six water monomers for seed {seed}")
        axis = rng.normal(size=3)
        axis = axis / np.linalg.norm(axis)
        angle = float(rng.uniform(0.0, 2.0 * np.pi))
        cross = np.array(
            [
                [0.0, -axis[2], axis[1]],
                [axis[2], 0.0, -axis[0]],
                [-axis[1], axis[0], 0.0],
            ]
        )
        rotation = (
            np.eye(3) * np.cos(angle)
            + np.sin(angle) * cross
            + (1.0 - np.cos(angle)) * np.outer(axis, axis)
        )
        placed.append(_ISOLATED_WATER @ rotation.T + center)
        oxygens.append(center)
    return np.vstack(placed)


def _pyscf_energy_forces(atoms) -> tuple[float, np.ndarray]:
    """PySCF 2.14.0 RKS, PBE/6-31G*, grid level 3. Energy eV, forces eV/A."""
    _require_package("pyscf", PYSCF_VERSION)
    from ase.units import Bohr, Hartree
    from pyscf import dft, gto

    labels = [
        f"{sym} {x:.10f} {y:.10f} {z:.10f}"
        for sym, (x, y, z) in zip(atoms.get_chemical_symbols(), atoms.get_positions())
    ]
    molecule = gto.M(
        atom="; ".join(labels),
        basis="6-31g*",
        unit="Angstrom",
        charge=0,
        spin=0,
        verbose=0,
    )
    mf = dft.RKS(molecule)
    mf.xc = "PBE"
    mf.grids.level = 3
    energy = float(mf.kernel())
    gradient = np.asarray(mf.nuc_grad_method().kernel(), dtype=float)
    return energy * Hartree, -gradient * (Hartree / Bohr)


def _pet_calculator():
    _require_package("pet-mad", PET_MAD_VERSION)
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import torch
    from pet_mad.calculator import PETMADCalculator

    torch.set_num_threads(1)
    return PETMADCalculator(version=PET_MAD_CHECKPOINT, device="cpu")


def _counting_inner(inner, counter: LennardJones):
    from ase.calculators.calculator import Calculator, all_changes

    class _Wrap(Calculator):
        implemented_properties = ["energy", "forces"]

        def calculate(self, atoms=None, properties=None, system_changes=all_changes):
            Calculator.calculate(self, atoms, properties, system_changes)
            if counter.calls >= counter.cap:
                raise BudgetExhausted
            inner.calculate(atoms, properties, system_changes)
            energy = float(inner.results["energy"])
            forces = np.asarray(inner.results["forces"], dtype=float)
            counter.calls += 1
            if energy < counter.best:
                counter.best = energy
            if counter.calls_to_hit is None and energy <= counter.reference + TOL:
                counter.calls_to_hit = counter.calls
                counter.results = {"energy": energy, "forces": forces}
                raise HitReached
            counter.results = {"energy": energy, "forces": forces}
            self.results = {"energy": energy, "forces": forces}

    return _Wrap()


def _counting_pyscf(counter: LennardJones):
    from ase.calculators.calculator import Calculator, all_changes

    class _Wrap(Calculator):
        implemented_properties = ["energy", "forces"]

        def calculate(self, atoms=None, properties=None, system_changes=all_changes):
            Calculator.calculate(self, atoms, properties, system_changes)
            if counter.calls >= counter.cap:
                raise BudgetExhausted
            energy, forces = _pyscf_energy_forces(atoms)
            counter.calls += 1
            if energy < counter.best:
                counter.best = energy
            if counter.calls_to_hit is None and energy <= counter.reference + TOL:
                counter.calls_to_hit = counter.calls
                raise HitReached
            self.results = {"energy": energy, "forces": forces}

    return _Wrap()


def run_water(method: str, system: str, seed: int, budget: int, reference: float) -> dict:
    from ase import Atoms
    from ase.optimize.minimahopping import MinimaHopping

    counter = LennardJones(budget, reference)
    positions = water_start(seed)
    symbols = ["O", "H", "H"] * 6
    if system == "h2o6_pbe":
        calculator = _counting_pyscf(counter)
    elif system == "h2o6_petmad":
        calculator = _counting_inner(_pet_calculator(), counter)
    else:
        raise SystemExit(f"unknown water system {system}")
    atoms = Atoms(
        symbols=symbols,
        positions=positions,
        cell=[WATER_CELL_A, WATER_CELL_A, WATER_CELL_A],
        pbc=False,
    )
    atoms.calc = calculator
    started = time.perf_counter()
    if method == "ase_mh":
        from ase.optimize.minimahopping import ComparePositions

        work = ROOT / "results" / "raw" / "competitors" / "ase_mh" / system / str(seed)
        work.mkdir(parents=True, exist_ok=True)
        log_path = work / "hop.log"
        if log_path.exists():
            log_path.unlink()

        def _match_symbols(self, atoms1, atoms2):
            """ASE 3.29 deletes np.nan when a symbol has no partner."""
            atoms2 = atoms2.copy()
            atoms2.set_constraint()
            dmax = 0.0
            for atom1 in atoms1:
                best_index = None
                best_distance = float("inf")
                for index, atom2 in enumerate(atoms2):
                    if atom2.symbol != atom1.symbol:
                        continue
                    distance = float(np.linalg.norm(atom1.position - atom2.position))
                    if distance < best_distance:
                        best_index = index
                        best_distance = distance
                if best_index is None:
                    return float("inf")
                if best_distance > dmax:
                    dmax = best_distance
                del atoms2[int(best_index)]
            return dmax

        ComparePositions._indistinguishable_compare = _match_symbols
        previous = os.getcwd()
        os.chdir(work)
        try:
            hop = MinimaHopping(atoms, T0=0.8, Ediff0=0.5, fmax=0.05, logfile=str(log_path))
            try:
                with contextlib.redirect_stdout(sys.stderr):
                    hop(totalsteps=budget)
            except (BudgetExhausted, HitReached):
                pass
        finally:
            os.chdir(previous)
    elif method == "agox":
        _enable_agox()
        from agox.algorithms import BasinHopping, BasinHoppingConfig
        from agox.algorithms.config import ProblemConfig, RunConfig

        work = ROOT / "results" / "raw" / "competitors" / "agox" / system / str(seed)
        work.mkdir(parents=True, exist_ok=True)
        template = Atoms(cell=[WATER_CELL_A, WATER_CELL_A, WATER_CELL_A], pbc=False)
        problem = ProblemConfig(
            template=template,
            symbols="O6H12",
            calculator=calculator,
            confinement_cell=np.eye(3) * 16.0,
            confinement_corner=np.array([12.0, 12.0, 12.0]),
        )
        run = RunConfig(seed=seed, path=work, cpu_count=1, ray_tmp_dir=work)
        search = BasinHopping(BasinHoppingConfig(), problem, run)
        try:
            with contextlib.redirect_stdout(sys.stderr):
                search.run(budget)
        except (BudgetExhausted, HitReached):
            pass
        if counter.calls == 0:
            raise SystemExit("AGOX returned without a force evaluation")
    else:
        raise SystemExit(f"unknown method {method}")
    wall = time.perf_counter() - started
    row = _row(method, seed, 18, budget, reference, counter, wall)
    row["calculator"] = system
    return row


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    method, system, seed_s, n_s, budget_s, reference_s, datafile, tag = args
    seed = int(seed_s)
    n = int(n_s)
    budget = int(budget_s)
    reference = float(reference_s)
    if system.startswith("h2o6_") and method in {"ase_mh", "agox"}:
        row = run_water(method, system, seed, budget, reference)
    elif method == "gmin":
        row = run_gmin(n, seed, budget, reference, datafile, tag)
    elif method == "ase_mh":
        row = run_ase_mh(n, seed, budget, reference, system)
    elif method == "agox":
        row = run_agox(n, seed, budget, reference, system)
    else:
        raise SystemExit(f"unknown method {method}")
    row["system"] = system
    print(json.dumps(row, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
