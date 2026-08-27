#!/usr/bin/env python3
"""Analyze paired shared/private-bank molecular and slab campaigns."""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from workflow.jcc.analyze_hard_lj import EnsembleOutcome, paired_posterior
from workflow.jcc.artifact_integrity import verify_declared_sha256, verify_sha256s


TARGETS = {
    "h2o2": -276.168547,
    "h2o4": -553.064301,
    "h2o6": -829.846965,
    "cuh2": -415.971529,
}
SOAP_MODES = ("flexible", "rigid", "off")

STATUS = re.compile(r"\bcharged (\d+)\s+converged \d+/\d+\s+arm (shared|control)\b")
ENCOUNTER = re.compile(
    r"\bencounter target=([^ ]+) "
    r"(?:(found) charged=(\d+) hops=(\d+)|(censored) charged=(\d+))\b"
)


@dataclass(frozen=True)
class CausalClock:
    """Fields that must match inside one shared/control pair."""

    per_replica_budget: int
    aggregate_budget: int
    bank_slice: int
    bank_sync_interval: int
    seed_base: int
    bank_capacity: int
    target_tolerance: float
    source_commit: str
    rgpot_source_commit: str
    rgpot_pixi_lock_sha256: str
    resolved_config_sha256: str
    binary_sha256: str
    engine_sha256: str
    runner_sha256: str
    server_sha256: str
    peek_sha256: str
    input_sha256: str | None


@dataclass(frozen=True)
class MolecularEnsemble:
    """One completed four-replica bank ensemble."""

    outcome: EnsembleOutcome
    causal_clock: CausalClock


def _manifest(ensemble: Path) -> dict[str, str]:
    if not (ensemble / "TERMINAL_OK").is_file():
        raise ValueError(f"ensemble {ensemble} has no TERMINAL_OK marker")
    verify_sha256s(ensemble)
    path = ensemble / "run.manifest"
    try:
        lines = path.read_text().splitlines()
    except OSError as error:
        raise ValueError(f"cannot read manifest {path}: {error}") from error
    values: dict[str, str] = {}
    for line in lines:
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in values:
            raise ValueError(f"manifest {path} repeats {key}")
        values[key] = value
    return values


def _positive_integer(manifest: dict[str, str], key: str, path: Path) -> int:
    try:
        value = int(manifest[key])
    except (KeyError, ValueError) as error:
        raise ValueError(f"manifest {path} has no valid {key}") from error
    if value < 1:
        raise ValueError(f"manifest {path} has a nonpositive {key}")
    return value


def _nonnegative_integer(manifest: dict[str, str], key: str, path: Path) -> int:
    try:
        value = int(manifest[key])
    except (KeyError, ValueError) as error:
        raise ValueError(f"manifest {path} has no valid {key}") from error
    if value < 0:
        raise ValueError(f"manifest {path} has a negative {key}")
    return value


def _sha256(manifest: dict[str, str], key: str, path: Path) -> str:
    value = manifest.get(key, "")
    if re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(f"manifest {path} has no valid {key}")
    return value


def _worker_encounter(
    path: Path,
    *,
    arm: str,
    target: float,
    per_replica_budget: int,
) -> int | None:
    try:
        output = path.read_text()
        errors = (path.parent / "stderr.log").read_text()
    except OSError as error:
        raise ValueError(
            f"cannot read worker logs below {path.parent}: {error}"
        ) from error
    if errors:
        raise ValueError(f"worker {path.parent} has nonempty stderr")
    if " own walk" in output:
        raise ValueError(f"worker {path.parent} reports an own walk transport fallback")
    if output.count("capnp bank ") != 1:
        raise ValueError(f"worker {path.parent} must report exactly one bank connection")
    statuses = STATUS.findall(output)
    if statuses != [(str(per_replica_budget), arm)]:
        raise ValueError(
            f"worker {path.parent} must report terminal charge "
            f"{per_replica_budget} and arm {arm} exactly once"
        )
    encounters = ENCOUNTER.findall(output)
    if len(encounters) != 1:
        raise ValueError(f"worker {path.parent} must report exactly one encounter")
    printed_target, found, found_charge, _hops, censored, censored_charge = encounters[
        0
    ]
    try:
        observed_target = float(printed_target)
    except ValueError as error:
        raise ValueError(
            f"worker {path.parent} has an invalid encounter target"
        ) from error
    if not math.isclose(observed_target, target, rel_tol=0.0, abs_tol=5e-9):
        raise ValueError(
            f"worker {path.parent} target {observed_target} does not match {target}"
        )
    if found:
        charged = int(found_charge)
        if charged < 1 or charged > per_replica_budget:
            raise ValueError(
                f"worker {path.parent} has an invalid found charge {charged}"
            )
        return charged
    if censored != "censored" or int(censored_charge) != per_replica_budget:
        raise ValueError(f"worker {path.parent} must censor at {per_replica_budget}")
    return None


def _completed_ensemble(
    ensemble: Path, *, system: str, arm: str, soap_mode: str
) -> MolecularEnsemble:
    manifest = _manifest(ensemble)
    manifest_path = ensemble / "run.manifest"
    topology = "shared" if arm == "shared" else "private_per_replica"
    expected = {
        "system": system,
        "arm": arm,
        "soap_mode": soap_mode,
        "requested_options": f"soap_mode={soap_mode},sharing={arm}",
        "ensemble": ensemble.name,
        "replicas": "4",
        "bank_topology": topology,
        "bank_sync": "charged_slices",
    }
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError(f"manifest {manifest_path} requires {key}={value}")

    per_replica_budget = _positive_integer(
        manifest, "per_replica_budget", manifest_path
    )
    aggregate_budget = _positive_integer(manifest, "aggregate_budget", manifest_path)
    bank_slice = _positive_integer(manifest, "bank_slice", manifest_path)
    seed_base = _nonnegative_integer(manifest, "seed_base", manifest_path)
    bank_capacity = _positive_integer(manifest, "bank_capacity", manifest_path)
    bank_sync_interval = _positive_integer(
        manifest, "bank_sync_interval", manifest_path
    )
    if aggregate_budget != 4 * per_replica_budget:
        raise ValueError(
            f"manifest {manifest_path} aggregate budget must equal four replica budgets"
        )
    try:
        target = float(manifest["target_energy"])
    except (KeyError, ValueError) as error:
        raise ValueError(
            f"manifest {manifest_path} has no valid target_energy"
        ) from error
    if not math.isclose(target, TARGETS[system], rel_tol=0.0, abs_tol=5e-9):
        raise ValueError(f"manifest {manifest_path} has the wrong target_energy")
    try:
        target_tolerance = float(manifest["target_tolerance"])
    except (KeyError, ValueError) as error:
        raise ValueError(
            f"manifest {manifest_path} has no valid target_tolerance"
        ) from error
    if not math.isclose(target_tolerance, 1e-3, rel_tol=0.0, abs_tol=1e-15):
        raise ValueError(f"manifest {manifest_path} has the wrong target_tolerance")
    source_commit = manifest.get("source_commit", "")
    if re.fullmatch(r"[0-9a-f]{40}", source_commit) is None:
        raise ValueError(f"manifest {manifest_path} has no full source_commit")
    rgpot_source_commit = manifest.get("rgpot_source_commit", "")
    if re.fullmatch(r"[0-9a-f]{40}", rgpot_source_commit) is None:
        raise ValueError(f"manifest {manifest_path} has no full rgpot_source_commit")
    rgpot_pixi_lock_sha256 = _sha256(
        manifest, "rgpot_pixi_lock_sha256", manifest_path
    )
    resolved_config_sha256 = _sha256(
        manifest, "resolved_config_sha256", manifest_path
    )
    verify_declared_sha256(
        ensemble / "resolved-config.json",
        resolved_config_sha256,
        "resolved_config_sha256",
    )

    workers = sorted((ensemble / "workers").glob("replica-*"))
    if [worker.name for worker in workers] != [
        f"replica-{replica}" for replica in range(4)
    ]:
        raise ValueError(f"ensemble {ensemble} must contain replicas 0 through 3")
    found = [
        _worker_encounter(
            worker / "stdout.log",
            arm=arm,
            target=target,
            per_replica_budget=per_replica_budget,
        )
        for worker in workers
    ]
    boundaries = [
        4
        * min(
            ((charged + bank_slice - 1) // bank_slice) * bank_slice,
            per_replica_budget,
        )
        for charged in found
        if charged is not None
    ]
    first = min(boundaries) if boundaries else None
    return MolecularEnsemble(
        EnsembleOutcome(first is not None, first, aggregate_budget),
        CausalClock(
            per_replica_budget=per_replica_budget,
            aggregate_budget=aggregate_budget,
            bank_slice=bank_slice,
            bank_sync_interval=bank_sync_interval,
            seed_base=seed_base,
            bank_capacity=bank_capacity,
            target_tolerance=target_tolerance,
            source_commit=source_commit,
            rgpot_source_commit=rgpot_source_commit,
            rgpot_pixi_lock_sha256=rgpot_pixi_lock_sha256,
            resolved_config_sha256=resolved_config_sha256,
            binary_sha256=_sha256(manifest, "binary_sha256", manifest_path),
            engine_sha256=_sha256(manifest, "engine_sha256", manifest_path),
            runner_sha256=_sha256(manifest, "runner_sha256", manifest_path),
            server_sha256=_sha256(manifest, "server_sha256", manifest_path),
            peek_sha256=_sha256(manifest, "peek_sha256", manifest_path),
            input_sha256=(
                _sha256(manifest, "input_sha256", manifest_path)
                if system == "cuh2"
                else None
            ),
        ),
    )


def _discover(
    root: Path, system: str, arm: str, soap_mode: str
) -> dict[str, MolecularEnsemble]:
    result: dict[str, MolecularEnsemble] = {}
    pattern = f"{system}-{soap_mode}-{arm}-*"
    for ensemble in sorted((root / system / arm).glob(pattern)):
        index = ensemble.name.rsplit("-", 1)[-1]
        result[index] = _completed_ensemble(
            ensemble, system=system, arm=arm, soap_mode=soap_mode
        )
    return result


def analyze_campaign(
    root: Path,
    system: str,
    *,
    soap_mode: str,
    draws: int = 100_000,
    seed: int = 0,
) -> dict[str, object]:
    """Analyze paired shared/private-bank ensembles for one physical system."""
    if system not in TARGETS:
        raise ValueError(f"unknown molecular/slab system {system}")
    if soap_mode not in SOAP_MODES:
        raise ValueError(f"unknown molecular/slab SOAP mode {soap_mode}")
    shared_ensembles = _discover(root, system, "shared", soap_mode)
    control_ensembles = _discover(root, system, "control", soap_mode)
    if set(shared_ensembles) != set(control_ensembles) or not shared_ensembles:
        raise ValueError(
            "campaign must contain matching shared/control ensemble indices"
        )
    indices = sorted(shared_ensembles)
    for index in indices:
        if (
            shared_ensembles[index].causal_clock
            != control_ensembles[index].causal_clock
        ):
            raise ValueError(
                f"paired ensemble {index} must have equal budgets and bank slices, "
                "seed block, synchronization cadence, capacity, and source commit"
            )
    shared = [shared_ensembles[index].outcome for index in indices]
    control = [control_ensembles[index].outcome for index in indices]
    posterior = paired_posterior(shared, control, draws=draws, seed=seed)
    return {
        "system": system,
        "soap_mode": soap_mode,
        "target": TARGETS[system],
        "posterior_draws": draws,
        "posterior_seed": seed,
        "ensemble_indices": indices,
        "paired_causal_clocks": {
            index: asdict(shared_ensembles[index].causal_clock) for index in indices
        },
        "shared": [asdict(outcome) for outcome in shared],
        "control": [asdict(outcome) for outcome in control],
        "paired_posterior": asdict(posterior),
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign_root", type=Path)
    parser.add_argument("system", choices=sorted(TARGETS))
    parser.add_argument("soap_mode", choices=SOAP_MODES)
    parser.add_argument("--draws", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args(argv)
    try:
        summary = analyze_campaign(
            arguments.campaign_root,
            arguments.system,
            soap_mode=arguments.soap_mode,
            draws=arguments.draws,
            seed=arguments.seed,
        )
    except ValueError as error:
        parser.error(str(error))
    payload = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    if arguments.output is None:
        print(payload, end="")
    else:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
