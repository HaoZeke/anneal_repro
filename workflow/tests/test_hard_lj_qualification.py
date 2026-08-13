import json
from pathlib import Path

import pytest

from workflow.jcc.validate_hard_lj_qualification import (
    QualificationError,
    validate_ensemble_traces,
)


def write_trace(path: Path, replica: int, slices: list[dict]) -> None:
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
        },
    ]
    records.extend(slices)
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


def slice_record(replica: int, index: int, role: str = "explore") -> dict:
    return {
        "kind": "slice",
        "replica": replica,
        "sequence": index + 1,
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
