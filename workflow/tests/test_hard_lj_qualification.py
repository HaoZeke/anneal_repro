import json
from pathlib import Path

import pytest

from workflow.jcc.validate_hard_lj_qualification import (
    QualificationError,
    validate_ensemble_traces,
)


def catalog_record(replica: int) -> dict:
    return {
        "kind": "admission",
        "replica": replica,
        "sequence": 2,
        "aggregate_charged": 7,
        "catalog_version": 3,
        "catalog_basin": replica,
        "catalog_mutation": "added",
        "catalog_evicted": [],
        "catalog_incumbent": replica,
    }


def write_trace(
    path: Path, replica: int, slices: list[dict], catalog: dict | None = None
) -> None:
    records = [
        {
            "kind": "manifest_header",
            "campaign": "jcc-development",
            "ensemble": "lj75-shared-0001",
            "sharing": True,
        },
        {
            "kind": "snapshot_refresh",
            "replica": replica,
            "sequence": 1,
            "aggregate_charged": 7,
            "catalog_version": 2,
            "policy_local_basin": replica,
            "policy_relation": "same_basin",
            "policy_total_visits": 4,
            "policy_singleton_basins": 4,
            "policy_local_basin_visits": 1,
            "policy_globally_saturated": False,
            "policy_local_basin_distance": 0.0,
            "policy_novelty": 0.75,
            "policy_transition_uncertainty": 0.5,
            "policy_query_energy": -397.0,
            "catalog_basin": None,
            "catalog_mutation": None,
            "catalog_evicted": None,
            "catalog_incumbent": None,
        },
        catalog if catalog is not None else catalog_record(replica),
    ]
    records.extend(slices)
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


def slice_record(replica: int, index: int, role: str = "explore") -> dict:
    return {
        "kind": "slice",
        "replica": replica,
        "sequence": index + 2,
        "aggregate_charged": 7 * index,
        "catalog_version": 2,
        "slice": index,
        "slice_current_basin": replica,
        "slice_active_relation": "same_basin",
        "slice_policy_role": role,
        "slice_policy_reason": "same_basin_explore",
        "slice_proposal_family": "descriptor_hole",
        "slice_sampled_basin": None,
        "slice_descriptor_step_norm": 0.25,
        "slice_cartesian_step_norm": 0.5,
        "slice_validation": "accepted",
        "slice_quench": "converged",
        "slice_adoption": "adopted",
        "slice_novelty": 0.75,
        "slice_energy": -397.492,
        "slice_charged_work": 7,
        "catalog_basin": None,
        "catalog_mutation": None,
        "catalog_evicted": None,
        "catalog_incumbent": None,
    }


def test_complete_four_replica_ensemble_is_accepted(tmp_path: Path) -> None:
    traces = []
    roles = ["local", "exploit", "explore", "leave"]
    for replica, role in enumerate(roles):
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1, role)])
        traces.append(trace)

    summary = validate_ensemble_traces(traces)

    assert summary.campaign == "jcc-development"
    assert summary.ensemble == "lj75-shared-0001"
    assert summary.replicas == (0, 1, 2, 3)
    assert summary.slice_count == 4
    assert summary.roles == frozenset(roles)


@pytest.mark.parametrize("family", ["transition_ride", "hyperband_reseed"])
def test_basin_directed_stationary_search_families_are_accepted(
    tmp_path: Path, family: str
) -> None:
    traces = []
    for replica in range(4):
        record = slice_record(replica, 1)
        record.update(
            slice_proposal_family=family,
            slice_sampled_basin=replica,
        )
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [record])
        traces.append(trace)

    summary = validate_ensemble_traces(traces)

    assert family in summary.proposal_families


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda record: record.update(slice=None), "null slice"),
        (lambda record: record.update(slice=2), "contiguous"),
        (
            lambda record: record.update(slice_policy_role=None),
            "slice_policy_role",
        ),
        (
            lambda record: record.update(slice_charged_work=-1),
            "slice_charged_work",
        ),
    ],
)
def test_incomplete_slice_evidence_is_rejected(
    tmp_path: Path, mutation, message: str
) -> None:
    traces = []
    for replica in range(4):
        record = slice_record(replica, 1)
        if replica == 2:
            mutation(record)
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [record])
        traces.append(trace)

    with pytest.raises(QualificationError, match=message):
        validate_ensemble_traces(traces)


def test_all_leave_ensemble_is_rejected(tmp_path: Path) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1, "leave")])
        traces.append(trace)

    with pytest.raises(QualificationError, match="all-leave"):
        validate_ensemble_traces(traces)


def test_rpc_fallback_evidence_is_rejected(tmp_path: Path) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1)])
        traces.append(trace)
    with traces[2].open("a", encoding="utf-8") as stream:
        stream.write(
            json.dumps(
                {
                    "kind": "rpc_fallback",
                    "replica": 2,
                    "sequence": 4,
                    "aggregate_charged": 7,
                }
            )
            + "\n"
        )

    with pytest.raises(QualificationError, match="rpc_fallback"):
        validate_ensemble_traces(traces)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda record: record.pop("catalog_basin"), "catalog_basin"),
        (
            lambda record: record.update(catalog_evicted=[9]),
            "added.*evictions",
        ),
        (
            lambda record: record.update(
                kind="admission", catalog_mutation="rejected_capacity"
            ),
            "rejected_capacity.*rejection",
        ),
        (
            lambda record: record.update(
                catalog_mutation=None,
                catalog_evicted=None,
                catalog_incumbent=None,
            ),
            "must all be null",
        ),
    ],
)
def test_malformed_catalog_evidence_is_rejected(
    tmp_path: Path, mutation, message: str
) -> None:
    traces = []
    for replica in range(4):
        catalog = catalog_record(replica)
        if replica == 2:
            mutation(catalog)
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1)], catalog)
        traces.append(trace)

    with pytest.raises(QualificationError, match=message):
        validate_ensemble_traces(traces)


def test_attempted_catalog_sample_requires_source_basin(tmp_path: Path) -> None:
    traces = []
    for replica in range(4):
        record = slice_record(replica, 1)
        if replica == 2:
            record.update(
                slice_proposal_family="catalog_sample",
                slice_validation="accepted",
                slice_adoption="adopted",
                slice_sampled_basin=None,
            )
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [record])
        traces.append(trace)

    with pytest.raises(QualificationError, match="slice_sampled_basin"):
        validate_ensemble_traces(traces)


def test_local_quench_rejection_is_a_complete_boundary(tmp_path: Path) -> None:
    traces = []
    for replica in range(4):
        record = slice_record(replica, 1, "local")
        record.update(
            slice_proposal_family="local",
            slice_validation="rejected",
            slice_quench="rejected",
            slice_adoption="not_attempted",
        )
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [record])
        traces.append(trace)

    summary = validate_ensemble_traces(traces)

    assert summary.slice_count == 4
    assert summary.roles == frozenset({"local"})


@pytest.mark.parametrize(
    ("validation", "adoption", "message"),
    [
        ("rejected", "adopted", "rejected validation"),
        ("accepted", "rejected", "accepted validation"),
    ],
)
def test_transition_failure_has_one_diagnostic_boundary(
    tmp_path: Path, validation: str, adoption: str, message: str
) -> None:
    traces = []
    for replica in range(4):
        record = slice_record(replica, 1)
        if replica == 2:
            record.update(
                slice_proposal_family="catalog_sample",
                slice_sampled_basin=7,
                slice_validation=validation,
                slice_adoption=adoption,
            )
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [record])
        traces.append(trace)

    with pytest.raises(QualificationError, match=message):
        validate_ensemble_traces(traces)


def _ensemble_with_workers(tmp_path: Path, worker_text: dict[int, str]) -> list[Path]:
    """A shared ensemble laid out as a campaign writes it: traces beside workers."""
    workers = tmp_path / "workers"
    workers.mkdir(parents=True, exist_ok=True)
    traces_dir = tmp_path / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    traces = []
    for replica in range(4):
        trace = traces_dir / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1)])
        traces.append(trace)
        (workers / f"replica-{replica}.out").write_text(
            worker_text.get(replica, "  isolated descriptor catalog 127.0.0.1:40701\n"),
            encoding="utf-8",
        )
    return traces


def test_shared_ensemble_with_reachable_catalog_is_accepted(tmp_path: Path) -> None:
    traces = _ensemble_with_workers(tmp_path, {})

    summary = validate_ensemble_traces(traces, require_worker_logs=True)

    assert summary.sharing is True


def test_shared_ensemble_that_fell_back_to_local_execution_is_rejected(
    tmp_path: Path,
) -> None:
    """A replica that lost its coordinator is a control wearing a shared label.

    The manifest still carries the sharing flag because that flag records
    the endpoint the run was given, so only the worker log shows it.
    """
    traces = _ensemble_with_workers(
        tmp_path,
        {
            2: "catalog 127.0.0.1:40701 unavailable (connection refused); "
            "local execution remains active\n"
        },
    )

    with pytest.raises(QualificationError, match="degraded to local execution"):
        validate_ensemble_traces(traces, require_worker_logs=True)


def test_shared_ensemble_without_worker_logs_is_rejected_on_the_campaign_path(
    tmp_path: Path,
) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        write_trace(trace, replica, [slice_record(replica, 1)])
        traces.append(trace)

    with pytest.raises(QualificationError, match="no worker logs"):
        validate_ensemble_traces(traces, require_worker_logs=True)
