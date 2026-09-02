#!/usr/bin/env python3
"""Validate one four-replica hard-LJ diagnostic ensemble."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


class QualificationError(ValueError):
    """An ensemble trace violates the hard-LJ qualification contract."""


@dataclass(frozen=True)
class QualificationSummary:
    """Canonical summary of one validated ensemble."""

    campaign: str
    ensemble: str
    sharing: bool
    replicas: tuple[int, ...]
    slice_count: int
    roles: frozenset[str]
    proposal_families: frozenset[str]
    maximum_aggregate_charged: int


ROLES = frozenset({"local", "exploit", "explore", "leave", "unavailable"})
PROPOSAL_FAMILIES = frozenset(
    {
        "local",
        "catalog_sample",
        "descriptor_hole",
        "population_reconfiguration",
        "boundary_transport",
        "transition_ride",
        "hyperband_reseed",
    }
)
SAMPLED_BASIN_FAMILIES = frozenset(
    {
        "catalog_sample",
        "population_reconfiguration",
        "boundary_transport",
        "transition_ride",
        "hyperband_reseed",
    }
)
VALIDATION_RESULTS = frozenset({"not_attempted", "accepted", "rejected"})
QUENCH_RESULTS = frozenset({"not_attempted", "converged", "rejected"})
ADOPTION_RESULTS = frozenset(
    {"not_attempted", "adopted", "not_improved", "rejected"}
)
CATALOG_FIELDS = (
    "catalog_basin",
    "catalog_mutation",
    "catalog_evicted",
    "catalog_incumbent",
)
ADMITTED_CATALOG_MUTATIONS = frozenset(
    {"added", "replaced_same_basin", "replaced_conflicts", "replaced_capacity"}
)
REJECTED_CATALOG_MUTATIONS = frozenset(
    {"rejected_same_basin", "rejected_conflict", "rejected_capacity"}
)
CATALOG_MUTATIONS = ADMITTED_CATALOG_MUTATIONS | REJECTED_CATALOG_MUTATIONS
SLICE_FIELDS = (
    "slice",
    "slice_current_basin",
    "slice_active_relation",
    "slice_policy_role",
    "slice_policy_reason",
    "slice_proposal_family",
    "slice_sampled_basin",
    "slice_descriptor_step_norm",
    "slice_cartesian_step_norm",
    "slice_validation",
    "slice_quench",
    "slice_adoption",
    "slice_novelty",
    "slice_energy",
    "slice_charged_work",
)


def _mapping(value: Any, context: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise QualificationError(f"{context} must be a JSON object")
    return value


def _nonnegative_integer(value: Any, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise QualificationError(f"{context} must be a nonnegative integer")
    return value


def _positive_integer(value: Any, context: str) -> int:
    value = _nonnegative_integer(value, context)
    if value == 0:
        raise QualificationError(f"{context} must be positive")
    return value


def _optional_nonnegative_integer(value: Any, context: str) -> int | None:
    if value is None:
        return None
    return _nonnegative_integer(value, context)


def _optional_finite(value: Any, context: str, *, nonnegative: bool) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise QualificationError(f"{context} must be numeric or null")
    result = float(value)
    if not math.isfinite(result):
        raise QualificationError(f"{context} must be finite")
    if nonnegative and result < 0.0:
        raise QualificationError(f"{context} must be nonnegative")
    return result


def _enum(value: Any, allowed: frozenset[str], context: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise QualificationError(f"{context} must be one of {sorted(allowed)}")
    return value


def _read_jsonl(path: Path) -> list[Mapping[str, Any]]:
    records: list[Mapping[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as error:
                    raise QualificationError(
                        f"invalid JSON at {path}:{line_number}: {error}"
                    ) from error
                records.append(_mapping(value, f"{path}:{line_number}"))
    except OSError as error:
        raise QualificationError(f"cannot read trace {path}: {error}") from error
    if not records:
        raise QualificationError(f"trace {path} is empty")
    return records


def _manifest(record: Mapping[str, Any], path: Path) -> tuple[str, str, bool]:
    if record.get("kind") != "manifest_header":
        raise QualificationError(f"trace {path} must begin with a manifest_header")
    campaign = record.get("campaign")
    ensemble = record.get("ensemble")
    sharing = record.get("sharing")
    if not isinstance(campaign, str) or not campaign:
        raise QualificationError(f"trace {path} campaign must be nonempty")
    if not isinstance(ensemble, str) or not ensemble:
        raise QualificationError(f"trace {path} ensemble must be nonempty")
    if not isinstance(sharing, bool):
        raise QualificationError(f"trace {path} sharing flag must be Boolean")
    return campaign, ensemble, sharing


def _validate_policy(record: Mapping[str, Any], context: str) -> None:
    relation = record.get("policy_relation")
    if relation is None:
        return
    _enum(
        relation,
        frozenset(
            {
                "empty",
                "incumbent",
                "same_basin",
                "unrelated_no_anchor",
                "unrelated_lower_anchor",
            }
        ),
        f"{context} policy_relation",
    )
    _optional_nonnegative_integer(record.get("policy_local_basin"), f"{context} policy_local_basin")
    for field in (
        "policy_total_visits",
        "policy_singleton_basins",
        "policy_local_basin_visits",
    ):
        _nonnegative_integer(record.get(field), f"{context} {field}")
    if not isinstance(record.get("policy_globally_saturated"), bool):
        raise QualificationError(f"{context} policy_globally_saturated must be Boolean")
    for field in (
        "policy_local_basin_distance",
        "policy_novelty",
        "policy_transition_uncertainty",
    ):
        if _optional_finite(record.get(field), f"{context} {field}", nonnegative=True) is None:
            raise QualificationError(f"{context} {field} cannot be null")
    if _optional_finite(
        record.get("policy_query_energy"),
        f"{context} policy_query_energy",
        nonnegative=False,
    ) is None:
        raise QualificationError(f"{context} policy_query_energy cannot be null")


def _validate_catalog(record: Mapping[str, Any], context: str) -> None:
    for field in CATALOG_FIELDS:
        if field not in record:
            raise QualificationError(f"{context} is missing {field}")
    basin = record["catalog_basin"]
    mutation = record["catalog_mutation"]
    evicted = record["catalog_evicted"]
    incumbent = record["catalog_incumbent"]
    if mutation is None:
        if any(value is not None for value in (basin, evicted, incumbent)):
            raise QualificationError(
                f"{context} catalog fields must all be null without a mutation"
            )
        return

    mutation = _enum(mutation, CATALOG_MUTATIONS, f"{context} catalog_mutation")
    _nonnegative_integer(basin, f"{context} catalog_basin")
    if not isinstance(evicted, list):
        raise QualificationError(f"{context} catalog_evicted must be an array")
    evicted_ids = [
        _nonnegative_integer(value, f"{context} catalog_evicted") for value in evicted
    ]
    if len(set(evicted_ids)) != len(evicted_ids):
        raise QualificationError(f"{context} catalog_evicted must contain unique basins")
    if _optional_nonnegative_integer(incumbent, f"{context} catalog_incumbent") is None:
        raise QualificationError(f"{context} catalog_incumbent cannot be null")

    kind = record.get("kind")
    if mutation in ADMITTED_CATALOG_MUTATIONS and kind != "admission":
        raise QualificationError(f"{context} {mutation} must be an admission event")
    if mutation in REJECTED_CATALOG_MUTATIONS and kind != "rejection":
        raise QualificationError(f"{context} {mutation} must be a rejection event")
    if mutation in {
        "added",
        "replaced_same_basin",
        "rejected_same_basin",
        "rejected_conflict",
        "rejected_capacity",
    } and evicted_ids:
        raise QualificationError(f"{context} {mutation} cannot report evictions")
    if mutation == "replaced_conflicts" and not evicted_ids:
        raise QualificationError(
            f"{context} replaced_conflicts must report at least one eviction"
        )
    if mutation == "replaced_capacity" and len(evicted_ids) != 1:
        raise QualificationError(
            f"{context} replaced_capacity must report exactly one eviction"
        )


def _validate_slice(
    record: Mapping[str, Any], context: str, expected_slice: int
) -> tuple[str, str, int]:
    for field in SLICE_FIELDS:
        if field not in record:
            raise QualificationError(f"{context} is missing {field}")
    if record["slice"] is None:
        raise QualificationError(f"{context} has a null slice")
    index = _positive_integer(record["slice"], f"{context} slice")
    if index != expected_slice:
        raise QualificationError(
            f"{context} slice indices must be contiguous; expected {expected_slice}, got {index}"
        )
    _optional_nonnegative_integer(record["slice_current_basin"], f"{context} slice_current_basin")
    sampled_basin = _optional_nonnegative_integer(
        record["slice_sampled_basin"], f"{context} slice_sampled_basin"
    )
    relation = record["slice_active_relation"]
    if relation is not None:
        _enum(
            relation,
            frozenset(
                {
                    "empty",
                    "incumbent",
                    "same_basin",
                    "unrelated_no_anchor",
                    "unrelated_lower_anchor",
                }
            ),
            f"{context} slice_active_relation",
        )
    role = _enum(record["slice_policy_role"], ROLES, f"{context} slice_policy_role")
    reason = record["slice_policy_reason"]
    if not isinstance(reason, str) or not reason:
        raise QualificationError(f"{context} slice_policy_reason must be nonempty")
    family = _enum(
        record["slice_proposal_family"],
        PROPOSAL_FAMILIES,
        f"{context} slice_proposal_family",
    )
    for field in (
        "slice_descriptor_step_norm",
        "slice_cartesian_step_norm",
        "slice_novelty",
    ):
        _optional_finite(record[field], f"{context} {field}", nonnegative=True)
    _optional_finite(record["slice_energy"], f"{context} slice_energy", nonnegative=False)
    validation = _enum(
        record["slice_validation"], VALIDATION_RESULTS, f"{context} slice_validation"
    )
    _enum(record["slice_quench"], QUENCH_RESULTS, f"{context} slice_quench")
    adoption = _enum(
        record["slice_adoption"], ADOPTION_RESULTS, f"{context} slice_adoption"
    )
    if sampled_basin is not None and family not in SAMPLED_BASIN_FAMILIES:
        raise QualificationError(
            f"{context} slice_sampled_basin requires a basin-directed proposal family"
        )
    if family == "catalog_sample" and validation != "not_attempted" and sampled_basin is None:
        raise QualificationError(
            f"{context} attempted catalog validation requires slice_sampled_basin"
        )
    if family == "catalog_sample" and validation == "rejected" and adoption != "rejected":
        raise QualificationError(
            f"{context} rejected validation requires rejected adoption"
        )
    if (
        family == "catalog_sample"
        and validation == "accepted"
        and adoption not in {"adopted", "not_improved"}
    ):
        raise QualificationError(
            f"{context} accepted validation requires adopted or not_improved adoption"
        )
    charged = _nonnegative_integer(record["slice_charged_work"], f"{context} slice_charged_work")
    return role, family, charged


CATALOG_DEGRADATION_MARKER = "local execution remains active"


def _worker_logs(paths: Sequence[Path]) -> list[Path]:
    """Worker logs for the ensemble the traces belong to.

    The search walks up from a trace toward the ensemble root rather than
    assuming a fixed depth, so a trace layout that changes below the
    ensemble directory does not silently disable the check.
    """
    for path_value in paths:
        for parent in Path(path_value).resolve().parents:
            workers = parent / "workers"
            if workers.is_dir():
                return sorted(workers.glob("replica-*.out")) + sorted(
                    workers.glob("replica-*.err")
                )
    return []


def _assert_catalog_stayed_reachable(
    paths: Sequence[Path], *, require_logs: bool
) -> None:
    """Reject a shared ensemble whose replicas fell back to local execution.

    A replica that cannot reach its coordinator keeps searching alone and
    still writes a trace whose manifest carries the sharing flag, because
    that flag records the endpoint the run was given rather than the
    connection it obtained. Such an ensemble is a control wearing a shared
    label: it would enter the paired comparison on the shared side and
    move the estimate toward no difference. Structural trace validation
    cannot see this, so the worker logs are the evidence.
    """
    logs = _worker_logs(paths)
    if not logs:
        if require_logs:
            raise QualificationError(
                "shared ensemble has no worker logs to check for catalog degradation"
            )
        return
    degraded = []
    for log in logs:
        try:
            text = log.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            raise QualificationError(f"cannot read worker log {log}: {error}") from error
        if CATALOG_DEGRADATION_MARKER in text:
            degraded.append(log.name)
    if degraded:
        raise QualificationError(
            "shared ensemble degraded to local execution in "
            f"{', '.join(sorted(degraded))}; the catalog was unreachable"
        )


def validate_ensemble_traces(
    paths: Sequence[Path], *, require_worker_logs: bool = False
) -> QualificationSummary:
    """Validate four replica traces and return their canonical ensemble summary.

    ``require_worker_logs`` decides what an absent ``workers`` directory
    means. Structural callers validate synthetic traces that have no such
    directory, so the default treats it as out of scope. The command line
    admits campaign artifacts, where the directory is always written and
    its absence hides the one failure the traces cannot show, so it sets
    the flag.
    """
    if len(paths) != 4:
        raise QualificationError(f"an ensemble requires four traces, got {len(paths)}")
    manifests: set[tuple[str, str, bool]] = set()
    replicas: set[int] = set()
    roles: set[str] = set()
    families: set[str] = set()
    total_slices = 0
    maximum_aggregate = 0

    for path_value in paths:
        path = Path(path_value)
        records = _read_jsonl(path)
        manifests.add(_manifest(records[0], path))
        if any(record.get("kind") == "manifest_header" for record in records[1:]):
            raise QualificationError(f"trace {path} contains multiple manifest headers")
        trace_replica: int | None = None
        last_sequence = 0
        last_aggregate = 0
        expected_slice = 1
        for line_number, record in enumerate(records[1:], 2):
            context = f"{path}:{line_number}"
            replica = _nonnegative_integer(record.get("replica"), f"{context} replica")
            if trace_replica is None:
                trace_replica = replica
            elif replica != trace_replica:
                raise QualificationError(f"trace {path} mixes replica identities")
            sequence = _positive_integer(record.get("sequence"), f"{context} sequence")
            if sequence <= last_sequence:
                raise QualificationError(f"{context} sequence must increase monotonically")
            last_sequence = sequence
            aggregate = _nonnegative_integer(
                record.get("aggregate_charged"), f"{context} aggregate_charged"
            )
            if aggregate < last_aggregate:
                raise QualificationError(f"{context} aggregate charged work regressed")
            last_aggregate = aggregate
            maximum_aggregate = max(maximum_aggregate, aggregate)
            _validate_policy(record, context)
            _validate_catalog(record, context)
            if record.get("kind") == "slice":
                role, family, _ = _validate_slice(record, context, expected_slice)
                roles.add(role)
                families.add(family)
                expected_slice += 1
                total_slices += 1
        if trace_replica is None:
            raise QualificationError(f"trace {path} contains no replica events")
        if expected_slice == 1:
            raise QualificationError(f"trace {path} contains no slice diagnostics")
        if trace_replica in replicas:
            raise QualificationError(f"replica {trace_replica} appears in multiple traces")
        replicas.add(trace_replica)

    if len(manifests) != 1:
        raise QualificationError("all traces must share one campaign, ensemble, and sharing flag")
    if replicas != {0, 1, 2, 3}:
        raise QualificationError(f"ensemble replicas must equal [0, 1, 2, 3], got {sorted(replicas)}")
    campaign, ensemble, sharing = manifests.pop()
    if sharing and roles == {"leave"}:
        raise QualificationError("shared ensemble exhibits an all-leave policy collapse")
    if sharing:
        _assert_catalog_stayed_reachable(paths, require_logs=require_worker_logs)
    return QualificationSummary(
        campaign=campaign,
        ensemble=ensemble,
        sharing=sharing,
        replicas=tuple(sorted(replicas)),
        slice_count=total_slices,
        roles=frozenset(roles),
        proposal_families=frozenset(families),
        maximum_aggregate_charged=maximum_aggregate,
    )


def _json_summary(summary: QualificationSummary) -> dict[str, Any]:
    result = asdict(summary)
    result["roles"] = sorted(summary.roles)
    result["proposal_families"] = sorted(summary.proposal_families)
    return result


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", nargs=4, type=Path)
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args(argv)
    try:
        summary = validate_ensemble_traces(arguments.traces, require_worker_logs=True)
    except QualificationError as error:
        parser.error(str(error))
    payload = json.dumps(_json_summary(summary), indent=2, sort_keys=True) + "\n"
    if arguments.output is None:
        print(payload, end="")
    else:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(payload, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
