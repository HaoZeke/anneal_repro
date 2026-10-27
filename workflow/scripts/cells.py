"""Fail-closed launchers for one paper search cell.

Potentials come from rgpot. This package does not bind a potential and it
does not invent an energy when the binary or the reference is missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

from workflow.scripts.config_stack import load_stack
from workflow.scripts.seal_job import job_fields, seal


_SEED_LINE = re.compile(
    r"^  seed (?P<seed>\d+): best (?P<best>[-+]?\d+\.\d+)"
    r"  hops \d+  screened \d+  charged (?P<charged>\d+) ",
    re.M,
)
_CROSSED = re.compile(
    r"crossed at hop \d+ of \d+ \([^)]*\), (?P<charged>\d+) charged"
)
_PRESET_TOKEN = {"recommended": "rec", "derived": "derived"}


def block_reason(spec: dict) -> str | None:
    """Return why this cell must not run. None means the binary may start."""
    if spec.get("inputs_ready") is False and not spec.get("launch_allowed"):
        return spec.get("closed_reason") or "handoff/anneal-repro-inputs is not in this tree"
    if spec.get("potential") != "rgpot":
        return "potential must be rgpot; anneal binds none of its own"
    if spec.get("kind") == "occupancy" and not spec.get("occupancy_allowed"):
        return "occupancy is disabled; the 48-core allocation is not the default"
    reference = spec.get("reference_file")
    if reference is not None and reference == "":
        return "reference file is not configured"
    if isinstance(reference, str) and reference != "" and not Path(reference).is_file():
        return f"reference file is missing: {reference}"
    budget = spec.get("budget")
    if spec.get("budget_required", True) and (budget is None or int(budget) <= 0):
        return "budget is unset"
    binary = spec.get("binary") or ""
    if binary == "" or not Path(binary).is_file() or not os.access(binary, os.X_OK):
        return "rgpot binary is not configured"
    expected = spec.get("binary_sha256") or ""
    if expected:
        digest = hashlib.sha256(Path(binary).read_bytes()).hexdigest()
        if digest != expected:
            return f"binary sha256 is {digest}, expected {expected}"
    if spec.get("requires_slurm") and not os.environ.get("SLURM_JOB_ID"):
        return "this runner requires a scheduler allocation"
    for key in spec.get("required_paths", []):
        if not spec.get(key):
            return f"{key} is empty"
    out_root = spec.get("out_root")
    if out_root is None or out_root == "":
        return "out_root is empty"
    if ".." in Path(str(out_root)).parts:
        return "out_root contains '..'"
    return None


def _load(paths: list[str]) -> dict:
    return load_stack([Path(path) for path in paths])


def _base(config: dict, family: str) -> dict:
    block = config[family]
    return {
        "potential": block["potential"],
        "anneal_commit": config["anneal_commit"],
        "out_root": config.get("out_root", ""),
        "occupancy_allowed": bool(config.get("occupancy_allowed", False)),
        "inputs_ready": bool(config.get("repro_inputs_ready", False)),
        "budget_required": True,
    }


def spec_for(config: dict, family: str, wildcards: dict) -> dict:
    spec = _base(config, family if family != "water_crest" else "molecular")
    if family == "lj":
        block = config["lj"]["systems"][wildcards["system"]]
        system = wildcards["system"]
        preset = wildcards["preset"]
        launch_systems = set(config["lj"].get("launch_systems") or [])
        launch = (
            bool(config.get("launch_searches"))
            and system in launch_systems
            and preset in _PRESET_TOKEN
        )
        if block.get("budget_status") == "partial" or system == "lj150":
            closed = (
                "lj150-budget is partial: the copied rows use 4000000 calls, "
                "wall_seconds is elapsed time, and this cell is not launched"
            )
        elif system not in launch_systems:
            closed = f"{system} is outside the launched LJ matrix"
        elif not launch:
            closed = "LJ search launch is closed until launch_searches is true"
        else:
            closed = None
        spec.update(
            binary=config["lj"]["binary"],
            binary_sha256=config["lj"].get("binary_sha256", ""),
            system=system,
            method="library",
            mechanism=preset,
            seed=int(wildcards["seed"]),
            budget=int(block["budget"]),
            reference=block["energy"],
            n=int(block["n"]),
            preset=preset,
            launch_allowed=launch,
            closed_reason=closed,
        )
        return spec
    if family == "morse":
        rho = str(wildcards["rho"])
        size = str(wildcards["size"])
        spec.update(
            binary=config["morse"]["binary"],
            system=f"morse-{rho}-n{size}",
            method="morse",
            mechanism=f"rho-{rho}",
            seed=int(wildcards["seed"]),
            budget=int(config["morse"]["budget"]),
            reference=config["morse"]["energies"][rho][size],
        )
        return spec
    if family == "metal":
        block = config["metals"]["systems"][wildcards["system"]]
        spec.update(
            binary=config["metals"]["binary"],
            system=wildcards["system"],
            method=block["potential_name"],
            mechanism="rgpot",
            seed=int(wildcards["seed"]),
            budget=int(config["metals"]["budget"]),
            reference=block["energy"],
            reference_file=block["reference"],
            closed_reason=(
                "metal reference is recorded and the rgpot search binary is empty, "
                "so metal_cell stays fail-closed"
            ),
        )
        return spec
    if family == "surface":
        spec.update(
            binary=config["surfaces"]["binary"],
            system=f"{wildcards['slab']}-{wildcards['adsorbate']}",
            method="slab",
            mechanism="rgpot",
            seed=int(wildcards["seed"]),
            budget=int(config["surfaces"]["budget"]),
            reference=config["surfaces"]["cuh2_energy"],
            reference_file=wildcards["con"],
        )
        if not Path(wildcards["con"]).is_file():
            spec["reference_file"] = wildcards["con"]
        return spec
    if family in {"water_anneal", "water_crest"}:
        block = config["molecular"]["systems"][wildcards["system"]]
        binary_key = "anneal_binary" if family == "water_anneal" else "crest_binary"
        spec.update(
            binary=config["molecular"][binary_key],
            system=wildcards["system"],
            method=family,
            mechanism="rgpot",
            seed=int(wildcards["ensemble"]),
            budget=int(config["molecular"]["budget"]),
            reference=block["energy"],
            closed_reason=config["molecular"].get(
                "closed_reason",
                "water search is fail-closed until tblite and CREST match the pinned builds",
            ),
        )
        return spec
    if family == "competitor":
        methods = {item["name"]: item for item in config["competitors"]["methods"]}
        method = methods[wildcards["method"]]
        spec.update(
            binary=method["binary"],
            system=wildcards["system"],
            method=wildcards["method"],
            mechanism="rgpot",
            seed=int(wildcards["seed"]),
            budget=int(config["competitors"]["budget"]),
            reference=config["lj"]["systems"][wildcards["system"]]["energy"],
            note=method["note"],
            closed_reason=method.get(
                "note",
                "competitor binary is not configured",
            ),
        )
        return spec
    if family == "gofee":
        spec.update(
            binary=config["gofee"]["binary"],
            system=wildcards["system"],
            method="gofee",
            mechanism="equal-wall",
            seed=int(wildcards["seed"]),
            budget=int(config["gofee"]["budget"]),
            reference=config["lj"]["systems"][wildcards["system"]]["energy"],
            closed_reason=(
                "gofee-equal-wall is incomplete: no cost-share rows and no wall cap. "
                "The campaign stays on one CPU model and is not launched here."
            ),
        )
        return spec
    if family == "entropy":
        block = config["entropy"]["systems"][wildcards["system"]]
        spec.update(
            binary=config["entropy"]["binary"],
            system=wildcards["system"],
            method="library",
            mechanism=f"{wildcards['preset']}-{wildcards['arm']}",
            seed=int(wildcards["seed"]),
            budget=int(block["budget"]),
            reference=block["energy"],
            preset=wildcards["preset"],
            arm=wildcards["arm"],
            closed_reason=(
                "entropy-T per-seed rows are sealed inputs. The search is not rerun."
            ),
        )
        return spec
    if family == "ablation":
        spec.update(
            binary=config["ensemble"]["binary"],
            system=wildcards["system"],
            method="ablation",
            mechanism=wildcards["mechanism"],
            seed=int(wildcards["index"]),
            budget=int(config["ablations"]["budget"]),
            reference=config["lj"]["systems"][wildcards["system"]]["energy"],
            kind="ensemble",
            requires_slurm=True,
            required_paths=["source_tree", "qualifier_python", "ira_lib_dir"],
            source_tree=config["ensemble"]["source_tree"],
            qualifier_python=config["ensemble"]["qualifier_python"],
            ira_lib_dir=config["ensemble"]["ira_lib_dir"],
            arm=wildcards["arm"],
        )
        return spec
    if family == "ensemble":
        block = config["ensemble"]
        spec.update(
            binary=block["binary"],
            system=wildcards["system"],
            method=wildcards["arm"],
            mechanism="paired",
            seed=int(wildcards["index"]),
            budget=int(block["budget"]),
            reference=config["lj"]["systems"][wildcards["system"]]["energy"],
            kind="ensemble",
            requires_slurm=True,
            required_paths=["source_tree", "qualifier_python", "ira_lib_dir"],
            source_tree=block["source_tree"],
            qualifier_python=block["qualifier_python"],
            ira_lib_dir=block["ira_lib_dir"],
        )
        return spec
    if family == "occupancy":
        block = config["occupancy"]
        spec.update(
            binary=block["binary"],
            system=wildcards["system"],
            method="occupancy",
            mechanism="shared",
            seed=int(wildcards["index"]),
            budget=int(block["budgets"][wildcards["system"]]),
            reference=config["lj"]["systems"][wildcards["system"]]["energy"],
            kind="occupancy",
            closed_reason=(
                "occupancy ensemble stays fail-closed; the LJ38 calibration "
                "radius is an input and is not an ensemble measurement"
            ),
            requires_slurm=True,
            required_paths=["source_tree"],
            source_tree=block["source_tree"],
            budget_required=True,
        )
        return spec
    raise SystemExit(f"unknown family {family}")


def command_for(family: str, spec: dict) -> list[str] | None:
    """Argv that a handoff already recorded. Unknown families do not get a guess."""
    binary = spec["binary"]
    if family == "lj":
        # lj_cluster_search argv is n, budget, seed count, mode.
        # SEED_OFFSET selects the seed. recommended is the token rec.
        # derived is the patched token that calls Config::derived.
        return [
            binary,
            str(spec["n"]),
            str(spec["budget"]),
            "1",
            _PRESET_TOKEN[spec["preset"]],
        ]
    if family == "entropy":
        return [
            binary,
            str(spec["n"]),
            str(spec["seed"]),
            str(spec["budget"]),
            str(spec["reference"]),
            "0.001",
            spec["preset"],
            spec["arm"],
        ]
    return None


def parse_lj_stdout(text: str, seed: int) -> dict:
    """Best energy and charged calls from the example's seed line."""
    matches = [item for item in _SEED_LINE.finditer(text) if int(item.group("seed")) == seed]
    if len(matches) != 1:
        raise SystemExit(f"expected one seed line for {seed}, found {len(matches)}")
    crossed = _CROSSED.search(text)
    return {
        "best": Decimal(matches[0].group("best")),
        "charged": int(matches[0].group("charged")),
        "crossed": int(crossed.group("charged")) if crossed else None,
    }


def prepare(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--configfile", action="append", required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    parser.add_argument("--system", default="")
    parser.add_argument("--preset", default="")
    parser.add_argument("--seed", default="0")
    parser.add_argument("--rho", default="")
    parser.add_argument("--size", default="")
    parser.add_argument("--slab", default="")
    parser.add_argument("--adsorbate", default="")
    parser.add_argument("--con", default="")
    parser.add_argument("--ensemble", default="0")
    parser.add_argument("--method", default="")
    parser.add_argument("--arm", default="")
    parser.add_argument("--index", default="0")
    parser.add_argument("--mechanism", default="")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = prepare(argv)
    config = _load(args.configfile)
    spec = spec_for(config, args.family, vars(args))
    reason = block_reason(spec)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    argv_command = command_for(args.family, spec)
    if argv_command is None:
        print("no verified rgpot command for this family", file=sys.stderr)
        return 2
    small_dir = args.small_dir
    small_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    for key in (
        "RAYON_NUM_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[key] = "1"
    if args.family == "lj":
        env["SEED_OFFSET"] = str(spec["seed"])
    completed = subprocess.run(argv_command, check=False, capture_output=True, env=env)
    # Presets of one seed must not share a raw directory. Two lj_cell jobs
    # would otherwise overwrite stdout before the archive is packed.
    slot = str(spec.get("preset") or spec.get("mechanism") or "cell")
    raw_dir = (
        Path(spec["out_root"])
        / "cells"
        / args.family
        / spec["system"]
        / slot
        / str(spec["seed"])
    )
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "stdout.txt").write_bytes(completed.stdout)
    (raw_dir / "stderr.txt").write_bytes(completed.stderr)
    if completed.returncode != 0:
        sys.stderr.buffer.write(completed.stderr)
        return completed.returncode
    status = {
        "best_energy": None,
        "budget": spec["budget"],
        "family": args.family,
        "launched": True,
        "measurement": False,
        "method": spec["method"],
        "reference": spec.get("reference"),
        "seed": spec["seed"],
        "status": "ran_unparsed",
        "system": spec["system"],
    }
    if args.family == "lj":
        parsed = parse_lj_stdout(completed.stdout.decode("utf-8", errors="replace"), int(spec["seed"]))
        reference = Decimal(str(spec["reference"]))
        tolerance = Decimal("0.001")
        hit = parsed["best"] <= reference + tolerance
        status.update(
            best_energy=format(parsed["best"], "f"),
            calls=parsed["charged"],
            calls_to_hit=parsed["crossed"],
            hit=hit,
            measurement=True,
            preset=spec["preset"],
            runner_commit=config.get("anneal_source_commit", ""),
            status="produced-by-rule",
            tolerance=format(tolerance, "f"),
            binary_sha256=spec.get("binary_sha256") or "",
        )
    (small_dir / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    fields = job_fields(
        anneal_commit=spec["anneal_commit"],
        config_path=Path(args.configfile[-1]),
        seed=int(spec["seed"]),
        budget=int(spec["budget"]),
        system=str(spec["system"]),
        method=str(spec["method"]),
        mechanism=str(spec["mechanism"]),
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    archive = raw_dir.parent / f"{spec['system']}-{slot}-{spec['seed']}.tar.zst"
    seal(small_dir, raw_dir, archive, fields)
    return 0


if __name__ == "__main__":
    sys.exit(main())
