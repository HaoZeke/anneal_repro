"""Fail-closed launchers for one paper search cell.

Potentials come from rgpot. This package does not bind a potential and it
does not invent an energy when the binary or the reference is missing.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

from workflow.scripts.config_stack import load_stack
from workflow.scripts.seal_job import job_fields, seal
from workflow.scripts.vendor_pin import commit_from_gitrepo


_PRESET_TOKEN = {"recommended": "recommended", "derived": "derived"}


def _pin() -> str:
    gitrepo = Path(__file__).resolve().parents[2] / "anneal" / ".gitrepo"
    return commit_from_gitrepo(gitrepo.read_text(encoding="utf-8"))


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
        "anneal_commit": _pin(),
        "out_root": config.get("out_root", ""),
        "occupancy_allowed": bool(config.get("occupancy_allowed", False)),
        "inputs_ready": bool(config.get("repro_inputs_ready", False)),
        "budget_required": True,
    }


def spec_for(config: dict, family: str, wildcards: dict) -> dict:
    config_family = {
        "water_anneal": "molecular",
        "water_crest": "molecular",
        "competitor": "competitors",
    }.get(family, family)
    spec = _base(config, config_family)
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
        seed = int(wildcards["ensemble"])
        paper = wildcards["system"] == config["molecular"].get("paper_system", "h2o6")
        window = wildcards.get("window") or ""
        campaign = config["molecular"].get("water_campaign", "independent")
        if window == "independent":
            count = int(config["molecular"].get("independent_count", 96))
            in_range = campaign == "independent" and 0 <= seed < count
        elif window in {"window1", "window2", "window3"}:
            count = int(config["molecular"].get("ensemble_count", 32))
            in_range = 0 <= seed < count
        else:
            count = 0
            in_range = False
        launch = bool(config.get("launch_searches")) and paper and in_range
        if not paper:
            closed = f"{wildcards['system']} is outside the h2o6 paper cell"
        elif not config.get("launch_searches"):
            closed = "water launch is closed until launch_searches is true"
        elif window == "independent" and campaign != "independent":
            closed = "independent cells run when water_campaign is independent"
        elif not in_range:
            closed = f"seed {seed} is outside {window} ({count} runs)"
        else:
            closed = None
        spec.update(
            binary=config["molecular"][binary_key],
            system=wildcards["system"],
            method=family,
            mechanism="gfn2",
            seed=seed,
            budget=int(config["molecular"]["budget"]),
            reference=block["energy"],
            water_xyz=config["molecular"].get("water_xyz", ""),
            isomer_dir=config["molecular"].get(
                "isomer_dir", "workflow/molecular/isomers/gfn2"
            ),
            launch_allowed=launch,
            closed_reason=closed,
            environment="new",
            window=wildcards.get("window") or "",
            arm=wildcards.get("arm") or "",
        )
        return spec
    if family == "competitor":
        methods = {item["name"]: item for item in config["competitors"]["methods"]}
        for name in config["competitors"].get("v45_methods", []):
            methods.setdefault(name, {"name": name, "binary": "", "note": ""})
        method = methods[wildcards["method"]]
        seed = int(wildcards["seed"])
        system = wildcards["system"]
        gmin_lj75 = method["name"] == "gmin" and system == "lj75" and 1 <= seed <= 200
        root = Path(__file__).resolve().parents[2]
        coords = root / "workflow" / "lj_csm" / "gmin" / "lj75" / "coords" / f"coords.{seed}"
        data = root / "workflow" / "lj_csm" / "gmin" / "lj75" / "data"
        if gmin_lj75 and coords.is_file() and data.is_file():
            spec.update(
                binary=method["binary"],
                system=system,
                method="gmin",
                mechanism="sym",
                seed=seed,
                budget=int(config["lj"]["systems"]["lj75"]["budget"]),
                reference=config["lj"]["systems"]["lj75"]["energy"],
                n=int(config["lj"]["systems"]["lj75"]["n"]),
                tag="lj75-sym",
                data=str(data),
                coords=str(coords),
                runner="gmin",
                launch_allowed=True,
                closed_reason=None,
            )
            return spec
        v45 = _v45_cell(root, method["name"], system, seed)
        if v45 is not None:
            spec.update(v45)
            return spec
        spec.update(
            binary=method["binary"],
            system=system,
            method=wildcards["method"],
            mechanism="rgpot",
            seed=seed,
            budget=int(config["competitors"]["budget"]),
            reference=config["lj"]["systems"][system]["energy"],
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


def _v45_cell(root: Path, method: str, system: str, seed: int) -> dict | None:
    """LJ38 and LJ98 at the Table 5-6 caps. Other classes stay closed."""
    table = {
        "lj38": {
            "n": 38,
            "energy": -173.928427,
            "budget": 400_000,
            "first": 2000,
            "count": 72,
            "tag": "lj38-csm",
            "data": "resources/campaigns/lj-v4/gmin-data/data38csm",
        },
        "lj98": {
            "n": 98,
            "energy": -543.665361,
            "budget": 4_000_000,
            "first": 2000,
            "count": 48,
            "tag": "lj98-sym",
            "data": "resources/campaigns/lj-v4/gmin-data/data98",
        },
        "h2o6_pbe": {
            "n": 18,
            "budget": 4_000,
            "first": 0,
            "count": 32,
            "tag": "pyscf-pbe",
            "data": "workflow/molecular/isomers/gfn2",
            "water": True,
        },
        "h2o6_petmad": {
            "n": 18,
            "budget": 4_000,
            "first": 0,
            "count": 32,
            "tag": "pet-mad",
            "data": "workflow/molecular/isomers/gfn2",
            "water": True,
        },
    }
    if method not in {"gmin", "ase_mh", "agox"} or system not in table:
        return None
    block = table[system]
    if not block["first"] <= seed < block["first"] + block["count"]:
        return None
    data = root / block["data"]
    if block.get("water"):
        if method == "gmin":
            return None
        ref_path = root / "provenance" / "v45" / "water-references.json"
        document = json.loads(ref_path.read_text(encoding="utf-8"))
        energy = float(document[system]["reference"])
        mechanism = block["tag"]
    else:
        energy = block["energy"]
        mechanism = "lj"
    return {
        "system": system,
        "method": method,
        "mechanism": mechanism,
        "seed": seed,
        "budget": block["budget"],
        "reference": energy,
        "n": block["n"],
        "tag": block["tag"],
        "data": str(data),
        "runner": method,
        "v45": True,
        "launch_allowed": True,
        "closed_reason": None,
    }


def command_for(family: str, spec: dict) -> list[str] | None:
    """Argv that a handoff already recorded. Unknown families do not get a guess."""
    binary = spec["binary"]
    if family == "lj":
        # lj_board <n> <derived|recommended> <seed> <budget>
        # Ledger::stop_below stops at the first hit. force_to_hit is that count.
        return [
            binary,
            str(spec["n"]),
            _PRESET_TOKEN[spec["preset"]],
            str(spec["seed"]),
            str(spec["budget"]),
        ]
    if family == "water_anneal":
        return [binary, "gfn2", "good_turing"]
    if family == "water_crest":
        return [binary, "water.xyz", "-T", "1"]
    if family == "competitor" and spec.get("v45"):
        script = Path(__file__).resolve().parent / "competitor_v45.py"
        return [
            sys.executable,
            str(script),
            spec["runner"],
            spec["system"],
            str(spec["seed"]),
            str(spec["n"]),
            str(spec["budget"]),
            str(spec["reference"]),
            spec.get("data", ""),
            spec.get("tag", ""),
        ]
    if family == "competitor" and spec.get("runner") == "gmin":
        script = Path(__file__).resolve().parents[1] / "lj_csm" / "gmin_run_one.py"
        return [
            sys.executable,
            str(script),
            spec["tag"],
            str(spec["n"]),
            str(spec["seed"]),
            str(spec["budget"]),
            spec["data"],
            spec["coords"],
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


def parse_lj_board(text: str) -> dict:
    """One lj_board CSV line. calls_to_hit is empty on a miss."""
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != 1:
        raise SystemExit(f"lj_board returned {len(lines)} lines, expected 1")
    fields = next(csv.reader(lines))
    if len(fields) != 13:
        raise SystemExit(f"lj_board returned {len(fields)} fields, expected 13")
    force_to_hit = fields[7]
    return {
        "best": Decimal(fields[4]),
        "hit": fields[5] == "1",
        "force_count": int(fields[6]),
        "calls_to_hit": int(force_to_hit) if force_to_hit else None,
        "digest": fields[9],
    }


def parse_water_anneal(text: str) -> dict:
    """The seed block water_hexamer prints. first_hit_calls is none on a miss."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    if "best_energy" not in fields or "force_calls" not in fields:
        raise SystemExit("water_hexamer stdout has no seed block")
    first = fields.get("first_hit_calls", "none")
    # 3381f576 prints hit as 1, 0, or unscored. Unscored means the isomer
    # gate was not available, so a boolean would invent a miss.
    raw_hit = fields.get("hit", "")
    if raw_hit in {"1", "true"}:
        hit = True
    elif raw_hit in {"0", "false"}:
        hit = False
    else:
        hit = raw_hit
    best = fields["best_energy"]
    return {
        "best": None if best in {"inf", "+inf", "-inf", "NaN", "nan"} else Decimal(best),
        "hit": hit,
        "force_count": int(fields["force_calls"]),
        "calls_to_hit": None if first in {"", "none"} else int(first),
        "isomer_reason": fields.get("isomer_reason", ""),
        "isomer_gate_A": fields.get("isomer_gate_A", ""),
        "start_source": fields.get("start_source", ""),
        "wall_seconds": fields.get("wall_seconds", ""),
        "external_polish": fields.get("external_polish", ""),
    }


_NAMED_ISOMERS = {"prism", "cage", "book", "bag", "cyclic-chair", "cyclic-boat"}


def split_xyz_frames(text: str) -> list[str]:
    """One block per XYZ frame. A short tail is dropped."""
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


def crest_frame_score(text: str) -> tuple[int, int, str]:
    """Named isomers are inside the gate. The count is frames, then hits."""
    scored = 0
    hits = 0
    gate = ""
    for line in text.splitlines():
        if line.startswith("isomer_gate_A:"):
            gate = line.split(": ", 1)[1].strip()
        if not line.startswith("gofee_geometry:"):
            continue
        scored += 1
        marker = " isomer: "
        if marker not in line:
            continue
        name = line.split(marker, 1)[1].split()[0]
        if name in _NAMED_ISOMERS:
            hits += 1
    return scored, hits, gate


def shared_hardware_payload() -> tuple[str, str]:
    """One hardware document for both arms. The digest is the record."""
    from workflow.lj_csm.hardware import machine_record

    record = machine_record()
    record["openblas"] = "/usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblasp-r0.3.26.so"
    record["thread_caps"] = {
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "RAYON_NUM_THREADS": "1",
    }
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
    return payload, hashlib.sha256(payload.encode()).hexdigest()


def parse_gmin_row(text: str) -> dict:
    """The CSV line gmin_run_one writes. calls_to_hit is empty on a miss."""
    lines = [line for line in text.splitlines() if "," in line and not line.startswith("done ")]
    if len(lines) != 1:
        raise SystemExit(f"gmin_run_one returned {len(lines)} csv lines, expected 1")
    fields = next(csv.reader(lines))
    if len(fields) != 14:
        raise SystemExit(f"gmin row has {len(fields)} fields, expected 14")
    force_to_hit = fields[7]
    return {
        "best": Decimal(fields[4]),
        "hit": fields[5] == "1",
        "force_count": int(fields[6]) if fields[6] not in {"", "-1"} else None,
        "calls_to_hit": int(force_to_hit) if force_to_hit else None,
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
    parser.add_argument("--window", default="")
    parser.add_argument("--method", default="")
    parser.add_argument("--arm", default="")
    parser.add_argument("--index", default="0")
    parser.add_argument("--mechanism", default="")
    parser.add_argument("--binary", default="")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = prepare(argv)
    config = _load(args.configfile)
    spec = spec_for(config, args.family, vars(args))
    if args.binary:
        # water_anneal and water_crest run inside the raw directory. A
        # relative binary would be looked up there and not found.
        spec["binary"] = str(Path(args.binary).resolve())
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
    if spec.get("runner") == "gmin":
        # gmin_run_one changes directory before exec, so a relative binary
        # path would be looked up inside the seed directory.
        env["GMIN_BIN"] = str(Path(spec["binary"]).resolve())
        env["GMIN_RERUN"] = "1"
        env["OMP_NUM_THREADS"] = "1"
    # Presets of one seed must not share a raw directory. Two lj_cell jobs
    # would otherwise overwrite stdout before the archive is packed.
    slot = str(spec.get("preset") or spec.get("mechanism") or "cell")
    if args.family in {"water_anneal", "water_crest"} and spec.get("window"):
        raw_dir = (
            Path(spec["out_root"])
            / "cells"
            / "water"
            / spec["system"]
            / spec["window"]
            / (spec.get("arm") or args.family)
            / str(spec["seed"])
        )
    else:
        raw_dir = (
            Path(spec["out_root"])
            / "cells"
            / args.family
            / spec["system"]
            / slot
            / str(spec["seed"])
        )
    raw_dir.mkdir(parents=True, exist_ok=True)
    run_cwd = None
    if args.family in {"water_anneal", "water_crest"}:
        lib = Path(spec["binary"]).resolve().parent.parent / "lib"
        gnu = lib / "x86_64-linux-gnu"
        env["LD_LIBRARY_PATH"] = f"{lib}:{gnu}" if gnu.is_dir() else str(lib)
        env["RGPOT_XTB_ENGINE"] = str(lib / "libxtb_engine.so")
        env.pop("WATER_FORCE_BUDGET", None)
        env.pop("PAPER_SMOKE", None)
        env["WATER_SEED_COUNT"] = "1"
        env["WATER_SEED_FIRST"] = str(spec["seed"])
        env["TBLITE_BUILD"] = "fa8a4416e8fe093d0075bc10ac875494c2a449a9"
        isomer = spec.get("isomer_dir") or ""
        if isomer:
            env["WATER_ISOMER_DIR"] = str(Path(isomer).resolve())
        run_cwd = raw_dir
        xyz = Path(spec["water_xyz"])
        env.pop("WATER_POLISH_EXTERNAL", None)
        env.pop("CREST_BIN", None)
        env.pop("WATER_GOFEE_DIR", None)
        if args.family == "water_anneal":
            env["WATER_START_XYZ"] = str(xyz.resolve())
            if spec.get("arm") == "polish":
                crest_bin = Path(spec["binary"]).resolve().parent / "crest"
                env["WATER_POLISH_EXTERNAL"] = "1"
                env["CREST_BIN"] = str(crest_bin)
        else:
            (raw_dir / "water.xyz").write_bytes(xyz.read_bytes())
            env["CREST_ENGRAD_CAP"] = str(spec["budget"])
            env.pop("WATER_START_XYZ", None)
    started = time.perf_counter()
    completed = subprocess.run(
        argv_command, check=False, capture_output=True, env=env, cwd=run_cwd
    )
    process_wall = time.perf_counter() - started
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
        parsed = parse_lj_board(completed.stdout.decode("utf-8", errors="replace"))
        reference = Decimal(str(spec["reference"]))
        tolerance = Decimal("0.001")
        hit = parsed["best"] <= reference + tolerance
        if hit != parsed["hit"]:
            raise SystemExit("lj_board hit flag disagrees with best<=reference+0.001")
        digest = hashlib.sha256(Path(spec["binary"]).read_bytes()).hexdigest()
        status.update(
            best_energy=format(parsed["best"], "f"),
            calls=parsed["calls_to_hit"],
            calls_to_hit=parsed["calls_to_hit"],
            force_count=parsed["force_count"],
            hit=hit,
            measurement=True,
            preset=spec["preset"],
            runner_commit=_pin(),
            config_digest=parsed["digest"],
            status="produced-by-rule",
            tolerance=format(tolerance, "f"),
            binary_sha256=digest,
        )
    if args.family == "competitor" and spec.get("v45"):
        payload = json.loads(completed.stdout.decode("utf-8", errors="replace").strip().splitlines()[-1])
        reference = Decimal(str(spec["reference"]))
        tolerance = Decimal("0.001")
        best = Decimal(str(payload["best_energy"]))
        hit = best <= reference + tolerance
        if hit != bool(payload["hit"]):
            raise SystemExit("competitor hit flag disagrees with best<=reference+0.001")
        digest = hashlib.sha256(Path(spec["binary"]).read_bytes()).hexdigest()
        status.update(
            best_energy=format(best, "f"),
            calls=payload["calls_to_hit"],
            calls_to_hit=payload["calls_to_hit"],
            force_count=payload["force_count"],
            hit=hit,
            measurement=True,
            runner_commit=_pin(),
            status="produced-by-rule",
            tolerance=format(tolerance, "f"),
            binary_sha256=digest,
            wall_seconds=payload["wall_seconds"],
            notes=(
                "v4.5 head-to-head cell. calls_to_hit is empty on a miss. "
                "PAR-2 charges twice the cap on a miss."
            ),
        )
    if args.family == "competitor" and spec.get("runner") == "gmin" and not spec.get("v45"):
        parsed = parse_gmin_row(completed.stdout.decode("utf-8", errors="replace"))
        reference = Decimal(str(spec["reference"]))
        tolerance = Decimal("0.001")
        hit = parsed["best"] <= reference + tolerance
        if hit != parsed["hit"]:
            raise SystemExit("GMIN hit flag disagrees with best<=reference+0.001")
        digest = hashlib.sha256(Path(spec["binary"]).read_bytes()).hexdigest()
        status.update(
            best_energy=format(parsed["best"], "f"),
            calls=parsed["calls_to_hit"],
            calls_to_hit=parsed["calls_to_hit"],
            force_count=parsed["force_count"],
            hit=hit,
            measurement=True,
            runner_commit=_pin(),
            status="produced-by-rule",
            tolerance=format(tolerance, "f"),
            binary_sha256=digest,
            notes=(
                "Call PAR-2 58029.630 is this OptBench binary "
                "(wales-27058, Ubuntu gfortran 13.3.0, bundled BLAS). "
                "80459.495 is the later Wales svn tree sha256 "
                "e1a870ddbe16bb805581ff13c5749297a959bb2478b2e9421ba9b607328d3ccd, "
                "conda-forge gfortran 14.3 and OpenBLAS, on the same keywords."
            ),
        )
    if args.family == "water_anneal":
        parsed = parse_water_anneal(completed.stdout.decode("utf-8", errors="replace"))
        digest = hashlib.sha256(Path(spec["binary"]).read_bytes()).hexdigest()
        best = parsed["best"]
        start_bytes = Path(spec["water_xyz"]).read_bytes()
        _hardware, hardware_sha = shared_hardware_payload()
        status.update(
            best_energy=None if best is None else format(best, "f"),
            calls=parsed["calls_to_hit"],
            calls_to_hit=parsed["calls_to_hit"],
            force_count=parsed["force_count"],
            hit=parsed["hit"],
            isomer_reason=parsed["isomer_reason"],
            isomer_gate_A=parsed["isomer_gate_A"],
            start_source=parsed["start_source"],
            external_polish=parsed["external_polish"],
            wall_seconds=parsed["wall_seconds"],
            window=spec.get("window") or "",
            arm=spec.get("arm") or "anneal",
            start_sha256=hashlib.sha256(start_bytes).hexdigest(),
            hardware_sha256=hardware_sha,
            measurement=True,
            status="produced-by-rule",
            environment="new",
            binary_sha256=digest,
        )
    if args.family == "water_crest":
        text = completed.stdout.decode("utf-8", errors="replace")
        err = completed.stderr.decode("utf-8", errors="replace")
        capped = "CREST_ENGRAD_CAP reached" in text or "CREST_ENGRAD_CAP reached" in err
        digest = hashlib.sha256(Path(spec["binary"]).read_bytes()).hexdigest()
        anneal_bin = Path(spec["binary"]).resolve().parent / "water_hexamer"
        trajectory = raw_dir / "crest_dynamics.trj"
        frames_dir = raw_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        pieces = split_xyz_frames(trajectory.read_text(errors="replace")) if trajectory.is_file() else []
        for number, piece in enumerate(pieces):
            (frames_dir / f"f{number:04d}.xyz").write_text(piece)
        classify_env = env.copy()
        classify_env["WATER_GOFEE_DIR"] = str(frames_dir.resolve())
        classify_env["WATER_FORCE_BUDGET"] = "1"
        classify_env["WATER_SEED_COUNT"] = "1"
        classify_env["WATER_SEED_FIRST"] = "0"
        classify_env.pop("WATER_START_XYZ", None)
        classify_env.pop("WATER_POLISH_EXTERNAL", None)
        classify_env.pop("CREST_BIN", None)
        classify_env.pop("CREST_ENGRAD_CAP", None)
        classified = subprocess.run(
            [str(anneal_bin), "gfn2", "good_turing"],
            check=False,
            capture_output=True,
            env=classify_env,
            cwd=raw_dir,
        )
        (raw_dir / "classify-stdout.txt").write_bytes(classified.stdout)
        (raw_dir / "classify-stderr.txt").write_bytes(classified.stderr)
        if classified.returncode != 0:
            sys.stderr.buffer.write(classified.stderr)
            return classified.returncode
        scored, frame_hits, gate = crest_frame_score(
            classified.stdout.decode("utf-8", errors="replace")
        )
        start_bytes = Path(spec["water_xyz"]).read_bytes()
        _hardware, hardware_sha = shared_hardware_payload()
        status.update(
            calls=spec["budget"] if capped else None,
            calls_to_hit=None,
            hit=frame_hits > 0,
            frames_scored=scored,
            frames_hit=frame_hits,
            isomer_gate_A=gate,
            wall_seconds=f"{process_wall:.6f}",
            window=spec.get("window") or "",
            arm=spec.get("arm") or "crest",
            start_sha256=hashlib.sha256(start_bytes).hexdigest(),
            hardware_sha256=hardware_sha,
            measurement=True,
            status="produced-by-rule",
            environment="new",
            engrad_cap_reached=capped,
            binary_sha256=digest,
            classifier_sha256=hashlib.sha256(anneal_bin.read_bytes()).hexdigest(),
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
