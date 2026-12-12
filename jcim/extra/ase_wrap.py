"""Call the run_ase() of the pinned anneal tree outside its bench namespace.

Usage: ase_wrap.py ANNEAL_ROOT SYSTEM ARM SEED CAP_S WORKDIR

lj38 and lj98 use scripts/ase_panel/run_one.py; lj75 uses
scripts/ase_lj75/run_one.py. Nothing in those files is changed: this file
only skips their main(), which refuses any host not named "bench" and needs
sudo. The start geometry, the calculator, the optimiser tolerances, the
ASE constructor defaults and the counting are the tracked ones.
One evaluation is one LjCalculator.calculate() call (energy and forces of
one geometry). A miss is written with evals_to_hit equal to the budget.
"""

import importlib.util
import sys
from pathlib import Path


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    system, arm, seed, cap_s = sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
    work = Path(sys.argv[6]).resolve()
    sys.path.insert(0, str(root / "scripts"))
    sys.path.insert(0, str(root / "scripts" / "ase_panel"))
    import ase
    import numba
    import numpy

    if system == "lj75":
        module = load("ase_lj75_run_one", root / "scripts" / "ase_lj75" / "run_one.py")
        module.check_pair()
        budget = module.BUDGET
        row = module.run_ase(arm, seed, work, budget, cap_s)
    else:
        module = load("ase_panel_run_one", root / "scripts" / "ase_panel" / "run_one.py")
        module.check_lj()
        budget = module.SYSTEMS[system]["budget"]
        row = module.run_ase(system, arm, seed, work, cap_s, budget)
    hit = bool(row["hit"])
    evals = row["evals"] if hit else budget
    print("system,code,seed,budget,hit,evals_to_hit,charged,wall_s,best,stop,cap_s,inside_s,fmax,ase,numpy,numba")
    print(
        f"{system},{arm},{seed},{budget},{'true' if hit else 'false'},{evals},{row['charged']},"
        f"{row['wall']:.6f},{row['best']:.8f},{row['stop']},{cap_s:.1f},{row['inside']:.6f},"
        f"{module.FMAX[arm]},{ase.__version__},{numpy.__version__},{numba.__version__}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
