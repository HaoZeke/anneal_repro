#!/usr/bin/env python3
"""Analyze paired four-replica hard-LJ shared/control campaigns."""

from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence


REFERENCES = {
    "lj75": -397.492331,
    "lj98": -543.665361,
    "lj102": -569.363652,
    "lj104": -582.086642,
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


def _trace_slices(path: Path) -> tuple[str, bool, int, list[tuple[int, float | None]]]:
    try:
        records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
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
    paths: Sequence[Path], *, reference: float, tolerance: float = 1e-4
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
    if replicas != {0, 1, 2, 3}:
        raise ValueError(f"ensemble replicas must equal [0, 1, 2, 3], got {sorted(replicas)}")
    if not math.isfinite(reference) or tolerance < 0.0 or not math.isfinite(tolerance):
        raise ValueError("reference and tolerance must be finite with nonnegative tolerance")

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
    terminal = sum(cumulative)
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


def _discover(root: Path, system: str, arm: str) -> dict[str, list[Path]]:
    arm_root = root / system / arm
    result: dict[str, list[Path]] = {}
    for ensemble in sorted(arm_root.glob(f"{system}-{arm}-*")):
        traces = sorted((ensemble / "traces").glob("replica-*.jsonl"))
        if traces:
            result[ensemble.name.rsplit("-", 1)[-1]] = traces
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
        raise ValueError("campaign must contain matching shared/control ensemble indices")
    indices = sorted(shared_paths)
    shared = [
        trace_ensemble_outcome(shared_paths[index], reference=REFERENCES[system], tolerance=tolerance)
        for index in indices
    ]
    control = [
        trace_ensemble_outcome(control_paths[index], reference=REFERENCES[system], tolerance=tolerance)
        for index in indices
    ]
    posterior = paired_posterior(shared, control, draws=draws, seed=seed)
    return {
        "system": system,
        "reference": REFERENCES[system],
        "tolerance": tolerance,
        "ensemble_indices": indices,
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
