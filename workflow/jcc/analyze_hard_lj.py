#!/usr/bin/env python3
"""Analyze paired four-replica hard-LJ shared/control campaigns."""

from __future__ import annotations

import argparse
import json
import math
import random
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence

from workflow.jcc.artifact_integrity import verify_declared_sha256, verify_sha256s


REFERENCES = {
    "lj38": -173.928427,
    "lj55": -279.248470,
    "lj75": -397.492331,
    "lj98": -543.665361,
    "lj102": -569.363652,
    "lj104": -582.086642,
}

JCC_LJ_PROTOCOL = {
    "coordination_protocol": "jcc-lj-causal-v1",
    "shared_screen": "1",
    "shared_bias": "0",
    "entropic_bias": "0",
    "histo_screen": "0",
    "seam_ladder": "1",
    "frontier_exchange": "1",
    "coop_wells": "1",
    "bridge": "0",
    "difficulty": "0",
    "packing_pave": "0",
    "seam_patience": "800",
    "seam_trace": "0",
    "histo_radius": "1.4",
    "probe_interval": "8",
    "probe_scale": "0.2",
    "bridge_interval": "64",
    "quench_noise": "0",
    "temperature_ladder": "none",
    "md_engine": "none",
}


@dataclass(frozen=True)
class EnsembleOutcome:
    """First encounter at synchronized slice boundaries for one ensemble."""

    hit: bool
    first_encounter_charged: int | None
    terminal_charged: int


@dataclass(frozen=True)
class PairedPosterior:
    """Jeffreys-Dirichlet posterior for paired binary outcomes."""

    counts: dict[str, int]
    mean_difference: float
    credible_interval: tuple[float, float]
    probability_shared_better: float


@dataclass(frozen=True)
class HardLJClock:
    """Fields that must match inside one shared/control pair."""

    per_replica_budget: int
    aggregate_budget: int
    seed_base: int
    catalog_capacity: int
    census_radius: float
    slice: int
    coordination_protocol: str
    shared_screen: bool
    shared_bias: bool
    entropic_bias: bool
    histo_screen: bool
    seam_ladder: bool
    frontier_exchange: bool
    coop_wells: bool
    bridge: bool
    difficulty: bool
    packing_pave: bool
    seam_patience: int
    seam_trace: bool
    histo_radius: float
    probe_interval: int
    probe_scale: float
    bridge_interval: int
    quench_noise: float
    temperature_ladder: str | None
    md_engine: str | None
    transport_noise: float
    transport_radius: float
    population_interval: int
    wave: int
    max_hops: int | None
    source_commit: str
    resolved_config_sha256: str
    binary_sha256: str
    server_sha256: str
    runner_sha256: str
    qualifier_sha256: str
    calibration_sha256: str


@dataclass(frozen=True)
class CampaignEnsemble:
    """Completed traces and declared terminal budget for one ensemble."""

    paths: tuple[Path, ...]
    aggregate_budget: int
    causal_clock: HardLJClock


def _trace_slices(path: Path) -> tuple[str, bool, int, list[tuple[int, float | None]]]:
    try:
        records = [
            json.loads(line) for line in path.read_text().splitlines() if line.strip()
        ]
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read trace {path}: {error}") from error
    if not records or records[0].get("kind") != "manifest_header":
        raise ValueError(f"trace {path} must begin with a manifest_header")
    ensemble = records[0].get("ensemble")
    sharing = records[0].get("sharing")
    if not isinstance(ensemble, str) or not isinstance(sharing, bool):
        raise ValueError(f"trace {path} has an invalid manifest")

    replica: int | None = None
    slices: list[tuple[int, float | None]] = []
    expected = 1
    for record in records[1:]:
        if record.get("kind") == "rpc_fallback":
            raise ValueError(f"trace {path} contains rpc_fallback evidence")
        if record.get("kind") != "slice":
            continue
        record_replica = record.get("replica")
        if isinstance(record_replica, bool) or not isinstance(record_replica, int):
            raise ValueError(f"trace {path} has an invalid replica")
        if replica is None:
            replica = record_replica
        elif replica != record_replica:
            raise ValueError(f"trace {path} mixes replica identities")
        if record.get("slice") != expected:
            raise ValueError(f"trace {path} has non-contiguous slices")
        charged = record.get("slice_charged_work")
        if isinstance(charged, bool) or not isinstance(charged, int) or charged < 0:
            raise ValueError(f"trace {path} has invalid charged work")
        energy = record.get("slice_energy")
        if energy is not None:
            if isinstance(energy, bool) or not isinstance(energy, (int, float)):
                raise ValueError(f"trace {path} has invalid slice energy")
            energy = float(energy)
            if not math.isfinite(energy):
                raise ValueError(f"trace {path} has non-finite slice energy")
        slices.append((charged, energy))
        expected += 1
    if replica is None or not slices:
        raise ValueError(f"trace {path} contains no slice diagnostics")
    return ensemble, sharing, replica, slices


def trace_ensemble_outcome(
    paths: Sequence[Path],
    *,
    reference: float,
    tolerance: float = 1e-4,
    terminal_budget: int | None = None,
    expected_sharing: bool | None = None,
    expected_ensemble: str | None = None,
) -> EnsembleOutcome:
    """Reconstruct an ensemble encounter on common per-slice boundaries.

    Each boundary sums the cumulative charged work of all four replicas. This
    applies the same aggregate-work clock to shared and isolated controls even
    though only the shared coordinator observes asynchronous global totals.
    """
    if len(paths) != 4:
        raise ValueError(f"an ensemble requires four traces, got {len(paths)}")
    parsed = [_trace_slices(Path(path)) for path in paths]
    manifests = {(ensemble, sharing) for ensemble, sharing, _, _ in parsed}
    replicas = {replica for _, _, replica, _ in parsed}
    if len(manifests) != 1:
        raise ValueError("ensemble traces do not share one manifest")
    trace_ensemble, trace_sharing = next(iter(manifests))
    if expected_sharing is not None and trace_sharing != expected_sharing:
        raise ValueError(
            f"ensemble traces have sharing mode {trace_sharing}, "
            f"expected {expected_sharing}"
        )
    if expected_ensemble is not None and trace_ensemble != expected_ensemble:
        raise ValueError(
            f"trace ensemble {trace_ensemble} does not match {expected_ensemble}"
        )
    if replicas != {0, 1, 2, 3}:
        raise ValueError(
            f"ensemble replicas must equal [0, 1, 2, 3], got {sorted(replicas)}"
        )
    if not math.isfinite(reference) or tolerance < 0.0 or not math.isfinite(tolerance):
        raise ValueError(
            "reference and tolerance must be finite with nonnegative tolerance"
        )

    by_replica = {replica: slices for _, _, replica, slices in parsed}
    cumulative = [0, 0, 0, 0]
    best = [math.inf, math.inf, math.inf, math.inf]
    first: int | None = None
    rounds = max(len(slices) for slices in by_replica.values())
    for index in range(rounds):
        for replica in range(4):
            slices = by_replica[replica]
            if index >= len(slices):
                continue
            charged, energy = slices[index]
            cumulative[replica] += charged
            if energy is not None:
                best[replica] = min(best[replica], energy)
        if first is None and min(best) <= reference + tolerance:
            first = sum(cumulative)
    reconstructed_terminal = sum(cumulative)
    if terminal_budget is None:
        terminal = reconstructed_terminal
    else:
        if isinstance(terminal_budget, bool) or not isinstance(terminal_budget, int):
            raise ValueError("terminal budget must be an integer")
        if terminal_budget < reconstructed_terminal:
            raise ValueError(
                "terminal budget is smaller than reconstructed slice work: "
                f"{terminal_budget} < {reconstructed_terminal}"
            )
        terminal = terminal_budget
    return EnsembleOutcome(first is not None, first, terminal)


def _quantile(values: list[float], probability: float) -> float:
    values.sort()
    position = probability * (len(values) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return values[lower]
    fraction = position - lower
    return values[lower] * (1.0 - fraction) + values[upper] * fraction


def paired_posterior(
    shared: Sequence[EnsembleOutcome],
    control: Sequence[EnsembleOutcome],
    *,
    draws: int = 100_000,
    seed: int = 0,
) -> PairedPosterior:
    """Fit a Jeffreys-Dirichlet posterior to paired terminal successes."""
    if not shared or len(shared) != len(control):
        raise ValueError("shared and control campaigns must contain paired ensembles")
    if draws < 1:
        raise ValueError("posterior draws must be positive")
    counts = {"neither": 0, "shared_only": 0, "control_only": 0, "both": 0}
    for shared_outcome, control_outcome in zip(shared, control, strict=True):
        if shared_outcome.hit and control_outcome.hit:
            counts["both"] += 1
        elif shared_outcome.hit:
            counts["shared_only"] += 1
        elif control_outcome.hit:
            counts["control_only"] += 1
        else:
            counts["neither"] += 1

    order = ("neither", "shared_only", "control_only", "both")
    alpha = [counts[name] + 0.5 for name in order]
    rng = random.Random(seed)
    differences: list[float] = []
    better = 0
    for _ in range(draws):
        gamma = [rng.gammavariate(shape, 1.0) for shape in alpha]
        total = sum(gamma)
        difference = (gamma[1] - gamma[2]) / total
        differences.append(difference)
        better += difference > 0.0
    posterior_total = sum(alpha)
    mean = (alpha[1] - alpha[2]) / posterior_total
    return PairedPosterior(
        counts=counts,
        mean_difference=mean,
        credible_interval=(
            _quantile(differences, 0.025),
            _quantile(differences, 0.975),
        ),
        probability_shared_better=better / draws,
    )


def _completed_ensemble(ensemble: Path, *, system: str, arm: str) -> CampaignEnsemble:
    terminal_marker = ensemble / "TERMINAL_OK"
    if not terminal_marker.is_file():
        raise ValueError(f"ensemble {ensemble} has no TERMINAL_OK marker")
    qualification = ensemble / "qualification.json"
    if not qualification.is_file():
        raise ValueError(f"ensemble {ensemble} has no qualification.json artifact")
    verify_sha256s(ensemble)
    manifest_path = ensemble / "run.manifest"
    try:
        lines = manifest_path.read_text().splitlines()
    except OSError as error:
        raise ValueError(f"cannot read manifest {manifest_path}: {error}") from error
    manifest: dict[str, str] = {}
    for line in lines:
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in manifest:
            raise ValueError(f"manifest {manifest_path} repeats {key}")
        manifest[key] = value
    expected = {
        "system": system,
        "arm": arm,
        "ensemble": ensemble.name,
        "catalog_topology": (
            "shared" if arm == "shared" else "private_per_replica"
        ),
        "brain_topology": "wave_peers" if arm == "shared" else "singleton",
        "replicas": "4",
    }
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError(
                f"manifest {manifest_path} requires {key}={value}, "
                f"got {manifest.get(key)!r}"
            )
    for key, value in JCC_LJ_PROTOCOL.items():
        if manifest.get(key) != value:
            raise ValueError(
                f"manifest {manifest_path} requires {key}={value}, "
                f"got {manifest.get(key)!r}"
            )

    def positive_integer(key: str) -> int:
        try:
            value = int(manifest[key])
        except (KeyError, ValueError) as error:
            raise ValueError(f"manifest {manifest_path} has no valid {key}") from error
        if value < 1:
            raise ValueError(f"manifest {manifest_path} has a nonpositive {key}")
        return value

    def positive_float(key: str) -> float:
        try:
            value = float(manifest[key])
        except (KeyError, ValueError) as error:
            raise ValueError(f"manifest {manifest_path} has no valid {key}") from error
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError(f"manifest {manifest_path} has a nonpositive {key}")
        return value

    def nonnegative_integer(key: str) -> int:
        try:
            value = int(manifest[key])
        except (KeyError, ValueError) as error:
            raise ValueError(f"manifest {manifest_path} has no valid {key}") from error
        if value < 0:
            raise ValueError(f"manifest {manifest_path} has a negative {key}")
        return value

    def sha256(key: str) -> str:
        value = manifest.get(key, "")
        if re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ValueError(f"manifest {manifest_path} has no valid {key}")
        return value

    per_replica_budget = positive_integer("per_replica_budget")
    try:
        aggregate_budget = int(manifest["aggregate_budget"])
    except (KeyError, ValueError) as error:
        raise ValueError(
            f"manifest {manifest_path} has no valid aggregate_budget"
        ) from error
    if aggregate_budget < 1:
        raise ValueError(f"manifest {manifest_path} has a nonpositive aggregate_budget")
    if aggregate_budget != 4 * per_replica_budget:
        raise ValueError(
            "paired ensembles must have equal aggregate budgets, and each aggregate "
            "must equal four replica budgets"
        )
    try:
        census_radius = float(manifest["census_radius"])
    except (KeyError, ValueError) as error:
        raise ValueError(
            f"manifest {manifest_path} has no valid census_radius"
        ) from error
    if not math.isfinite(census_radius) or census_radius <= 0.0:
        raise ValueError(f"manifest {manifest_path} has a nonpositive census_radius")
    source_commit = manifest.get("source_commit", "")
    if re.fullmatch(r"[0-9a-f]{40}", source_commit) is None:
        raise ValueError(f"manifest {manifest_path} has no full source_commit")
    traces = tuple(sorted((ensemble / "traces").glob("replica-*.jsonl")))
    max_hops = (
        None
        if manifest.get("max_hops") == "none"
        else positive_integer("max_hops")
    )
    resolved_config_sha256 = sha256("resolved_config_sha256")
    verify_declared_sha256(
        ensemble / "resolved-config.json",
        resolved_config_sha256,
        "resolved_config_sha256",
    )
    return CampaignEnsemble(
        traces,
        aggregate_budget,
        HardLJClock(
            per_replica_budget=per_replica_budget,
            aggregate_budget=aggregate_budget,
            seed_base=nonnegative_integer("seed_base"),
            catalog_capacity=positive_integer("catalog_capacity"),
            census_radius=census_radius,
            slice=positive_integer("slice"),
            coordination_protocol=manifest["coordination_protocol"],
            shared_screen=manifest["shared_screen"] == "1",
            shared_bias=manifest["shared_bias"] == "1",
            entropic_bias=manifest["entropic_bias"] == "1",
            histo_screen=manifest["histo_screen"] == "1",
            seam_ladder=manifest["seam_ladder"] == "1",
            frontier_exchange=manifest["frontier_exchange"] == "1",
            coop_wells=manifest["coop_wells"] == "1",
            bridge=manifest["bridge"] == "1",
            difficulty=manifest["difficulty"] == "1",
            packing_pave=manifest["packing_pave"] == "1",
            seam_patience=int(manifest["seam_patience"]),
            seam_trace=manifest["seam_trace"] == "1",
            histo_radius=float(manifest["histo_radius"]),
            probe_interval=int(manifest["probe_interval"]),
            probe_scale=float(manifest["probe_scale"]),
            bridge_interval=int(manifest["bridge_interval"]),
            quench_noise=float(manifest["quench_noise"]),
            temperature_ladder=None,
            md_engine=None,
            transport_noise=positive_float("transport_noise"),
            transport_radius=positive_float("transport_radius"),
            population_interval=positive_integer("population_interval"),
            wave=positive_integer("wave"),
            max_hops=max_hops,
            source_commit=source_commit,
            resolved_config_sha256=resolved_config_sha256,
            binary_sha256=sha256("binary_sha256"),
            server_sha256=sha256("server_sha256"),
            runner_sha256=sha256("runner_sha256"),
            qualifier_sha256=sha256("qualifier_sha256"),
            calibration_sha256=sha256("calibration_sha256"),
        ),
    )


def _discover(root: Path, system: str, arm: str) -> dict[str, CampaignEnsemble]:
    arm_root = root / system / arm
    result: dict[str, CampaignEnsemble] = {}
    for ensemble in sorted(arm_root.glob(f"{system}-{arm}-*")):
        result[ensemble.name.rsplit("-", 1)[-1]] = _completed_ensemble(
            ensemble, system=system, arm=arm
        )
    return result


def analyze_campaign(
    root: Path,
    system: str,
    *,
    tolerance: float = 1e-4,
    draws: int = 100_000,
    seed: int = 0,
) -> dict[str, object]:
    """Analyze all paired ensembles for one system below a campaign root."""
    if system not in REFERENCES:
        raise ValueError(f"unknown hard-LJ system {system}")
    shared_paths = _discover(root, system, "shared")
    control_paths = _discover(root, system, "control")
    if set(shared_paths) != set(control_paths) or not shared_paths:
        raise ValueError(
            "campaign must contain matching shared/control ensemble indices"
        )
    indices = sorted(shared_paths)
    for index in indices:
        shared_budget = shared_paths[index].aggregate_budget
        control_budget = control_paths[index].aggregate_budget
        if shared_budget != control_budget:
            raise ValueError(
                f"paired ensemble {index} must have equal aggregate budgets, "
                f"got {shared_budget} and {control_budget}"
            )
        if shared_paths[index].causal_clock != control_paths[index].causal_clock:
            raise ValueError(
                f"paired ensemble {index} must have equal causal settings: "
                "replica budget, seed block, catalog parameters, calibration "
                "radius, synchronization cadence, and source commit"
            )
    shared = [
        trace_ensemble_outcome(
            shared_paths[index].paths,
            reference=REFERENCES[system],
            tolerance=tolerance,
            terminal_budget=shared_paths[index].aggregate_budget,
            expected_sharing=True,
            expected_ensemble=f"{system}-shared-{index}",
        )
        for index in indices
    ]
    control = [
        trace_ensemble_outcome(
            control_paths[index].paths,
            reference=REFERENCES[system],
            tolerance=tolerance,
            terminal_budget=control_paths[index].aggregate_budget,
            expected_sharing=False,
            expected_ensemble=f"{system}-control-{index}",
        )
        for index in indices
    ]
    posterior = paired_posterior(shared, control, draws=draws, seed=seed)
    return {
        "system": system,
        "reference": REFERENCES[system],
        "tolerance": tolerance,
        "posterior_draws": draws,
        "posterior_seed": seed,
        "ensemble_indices": indices,
        "paired_causal_clocks": {
            index: asdict(shared_paths[index].causal_clock) for index in indices
        },
        "shared": [asdict(outcome) for outcome in shared],
        "control": [asdict(outcome) for outcome in control],
        "paired_posterior": asdict(posterior),
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign_root", type=Path)
    parser.add_argument("system", choices=sorted(REFERENCES))
    parser.add_argument("--tolerance", type=float, default=1e-4)
    parser.add_argument("--draws", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args(argv)
    try:
        summary = analyze_campaign(
            arguments.campaign_root,
            arguments.system,
            tolerance=arguments.tolerance,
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
