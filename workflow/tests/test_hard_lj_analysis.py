import hashlib
import json
from pathlib import Path

import pytest

from workflow.jcc.analyze_hard_lj import (
    REFERENCES,
    EnsembleOutcome,
    analyze_campaign,
    paired_posterior,
    trace_ensemble_outcome,
)


RESOLVED_CONFIG = b'{"population":10}\n'
RESOLVED_CONFIG_SHA256 = hashlib.sha256(RESOLVED_CONFIG).hexdigest()


def _seal(root: Path) -> None:
    records = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            records.append(f"{digest}  ./{path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(records))


def test_hard_lj_references_cover_the_campaign_systems() -> None:
    assert REFERENCES == {
        "lj38": -173.928427,
        "lj55": -279.248470,
        "lj75": -397.492331,
        "lj98": -543.665361,
        "lj102": -569.363652,
        "lj104": -582.086642,
    }


def _write_trace(
    path: Path,
    replica: int,
    energies: list[float | None],
    charges: list[int],
    *,
    sharing: bool,
) -> None:
    records = [
        {
            "kind": "manifest_header",
            "campaign": "jcc-test",
            "ensemble": "lj75-shared-0000" if sharing else "lj75-control-0000",
            "sharing": sharing,
        }
    ]
    aggregate = 0
    for index, (energy, charged) in enumerate(zip(energies, charges, strict=True), 1):
        aggregate += charged
        records.append(
            {
                "kind": "slice",
                "replica": replica,
                "sequence": index,
                "aggregate_charged": aggregate,
                "slice": index,
                "slice_energy": energy,
                "slice_charged_work": charged,
            }
        )
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


def test_trace_outcome_uses_paired_slice_boundaries_and_retains_censoring(
    tmp_path: Path,
) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        energies = [-396.0, -396.5]
        if replica == 2:
            energies[1] = -397.4923
        _write_trace(trace, replica, energies, [5, 5], sharing=True)
        traces.append(trace)

    outcome = trace_ensemble_outcome(traces, reference=-397.492331, tolerance=1e-4)

    assert outcome.hit
    assert outcome.first_encounter_charged == 40
    assert outcome.terminal_charged == 40

    for replica, trace in enumerate(traces):
        _write_trace(trace, replica, [-396.0, -396.5], [5, 5], sharing=False)

    censored = trace_ensemble_outcome(traces, reference=-397.492331, tolerance=1e-4)

    assert not censored.hit
    assert censored.first_encounter_charged is None
    assert censored.terminal_charged == 40


def test_trace_outcome_uses_declared_terminal_budget_for_censoring(
    tmp_path: Path,
) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        _write_trace(trace, replica, [-396.0, -396.5], [5, 5], sharing=True)
        traces.append(trace)

    outcome = trace_ensemble_outcome(
        traces,
        reference=-397.492331,
        terminal_budget=44,
    )

    assert not outcome.hit
    assert outcome.first_encounter_charged is None
    assert outcome.terminal_charged == 44
    with pytest.raises(ValueError, match="terminal budget"):
        trace_ensemble_outcome(
            traces,
            reference=-397.492331,
            terminal_budget=39,
        )


def _write_completed_ensemble(
    root: Path,
    arm: str,
    *,
    terminal_budget: int,
    terminal_ok: bool = True,
) -> None:
    ensemble = root / "lj75" / arm / f"lj75-{arm}-0000"
    traces = ensemble / "traces"
    traces.mkdir(parents=True)
    for replica in range(4):
        _write_trace(
            traces / f"replica-{replica}.jsonl",
            replica,
            [-396.0, -396.5],
            [5, 5],
            sharing=arm == "shared",
        )
    (ensemble / "run.manifest").write_text(
        "\n".join(
            [
                "system=lj75",
                f"arm={arm}",
                f"ensemble=lj75-{arm}-0000",
                f"catalog_topology={'shared' if arm == 'shared' else 'private_per_replica'}",
                f"brain_topology={'wave_peers' if arm == 'shared' else 'singleton'}",
                "replicas=4",
                "wave=4",
                f"per_replica_budget={terminal_budget // 4}",
                f"aggregate_budget={terminal_budget}",
                "seed_base=0",
                "catalog_capacity=30",
                "census_radius=0.125",
                "slice=5",
                "coordination_protocol=jcc-lj-causal-v1",
                "shared_screen=1",
                "shared_bias=0",
                "entropic_bias=0",
                "histo_screen=0",
                "seam_ladder=1",
                "frontier_exchange=1",
                "coop_wells=1",
                "bridge=0",
                "difficulty=0",
                "packing_pave=0",
                "seam_patience=800",
                "seam_trace=0",
                "histo_radius=1.4",
                "probe_interval=8",
                "probe_scale=0.2",
                "bridge_interval=64",
                "quench_noise=0",
                "temperature_ladder=none",
                "md_engine=none",
                "transport_noise=0.05",
                "transport_radius=8.6602540378443873",
                "population_interval=10",
                "max_hops=none",
                "source_commit=6fb8179000000000000000000000000000000000",
                f"resolved_config_sha256={RESOLVED_CONFIG_SHA256}",
                f"binary_sha256={'a' * 64}",
                f"server_sha256={'b' * 64}",
                f"runner_sha256={'c' * 64}",
                f"qualifier_sha256={'f' * 64}",
                f"calibration_sha256={'d' * 64}",
            ]
        )
        + "\n"
    )
    (ensemble / "resolved-config.json").write_bytes(RESOLVED_CONFIG)
    (ensemble / "qualification.json").write_text(
        json.dumps(
            {
                "campaign": "jcc-test",
                "ensemble": f"lj75-{arm}-0000",
                "sharing": arm == "shared",
                "replicas": [0, 1, 2, 3],
            }
        )
        + "\n"
    )
    if terminal_ok:
        (ensemble / "TERMINAL_OK").touch()
    _seal(ensemble)


def test_campaign_uses_completed_manifest_budgets_and_requires_equal_pair(
    tmp_path: Path,
) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)

    summary = analyze_campaign(tmp_path, "lj75", draws=100, seed=9)

    assert summary["shared"][0]["terminal_charged"] == 44
    assert summary["control"][0]["terminal_charged"] == 44
    assert summary["posterior_draws"] == 100
    assert summary["posterior_seed"] == 9
    assert summary["paired_causal_clocks"]["0000"] == {
        "per_replica_budget": 11,
        "aggregate_budget": 44,
        "seed_base": 0,
        "catalog_capacity": 30,
        "census_radius": 0.125,
        "slice": 5,
        "coordination_protocol": "jcc-lj-causal-v1",
        "shared_screen": True,
        "shared_bias": False,
        "entropic_bias": False,
        "histo_screen": False,
        "seam_ladder": True,
        "frontier_exchange": True,
        "coop_wells": True,
        "bridge": False,
        "difficulty": False,
        "packing_pave": False,
        "seam_patience": 800,
        "seam_trace": False,
        "histo_radius": 1.4,
        "probe_interval": 8,
        "probe_scale": 0.2,
        "bridge_interval": 64,
        "quench_noise": 0.0,
        "temperature_ladder": None,
        "md_engine": None,
        "transport_noise": 0.05,
        "transport_radius": 8.6602540378443873,
        "population_interval": 10,
        "wave": 4,
        "max_hops": None,
        "source_commit": "6fb8179000000000000000000000000000000000",
        "resolved_config_sha256": RESOLVED_CONFIG_SHA256,
        "binary_sha256": "a" * 64,
        "server_sha256": "b" * 64,
        "runner_sha256": "c" * 64,
        "qualifier_sha256": "f" * 64,
        "calibration_sha256": "d" * 64,
    }

    control_manifest = tmp_path / "lj75/control/lj75-control-0000/run.manifest"
    control_manifest.write_text(
        control_manifest.read_text().replace(
            "aggregate_budget=44", "aggregate_budget=48"
        )
    )
    _seal(control_manifest.parent)
    with pytest.raises(ValueError, match="equal aggregate budgets"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_incomplete_ensemble(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(
        tmp_path, "control", terminal_budget=44, terminal_ok=False
    )

    with pytest.raises(ValueError, match="TERMINAL_OK"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_requires_equal_causal_settings(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    control_manifest = tmp_path / "lj75/control/lj75-control-0000/run.manifest"
    control_manifest.write_text(
        control_manifest.read_text().replace("seed_base=0", "seed_base=4")
    )
    _seal(control_manifest.parent)

    with pytest.raises(ValueError, match="equal causal settings"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_a_nonprotocol_coordination_channel(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared = tmp_path / "lj75/shared/lj75-shared-0000"
    manifest = shared / "run.manifest"
    manifest.write_text(manifest.read_text().replace("shared_screen=1", "shared_screen=0"))
    _seal(shared)

    with pytest.raises(ValueError, match="shared_screen=1"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_requires_equal_executable_artifacts(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    control_manifest = tmp_path / "lj75/control/lj75-control-0000/run.manifest"
    control_manifest.write_text(
        control_manifest.read_text().replace(
            f"binary_sha256={'a' * 64}", f"binary_sha256={'e' * 64}"
        )
    )
    _seal(control_manifest.parent)

    with pytest.raises(ValueError, match="equal causal settings"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_requires_equal_qualifier_artifacts(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    control = tmp_path / "lj75/control/lj75-control-0000"
    manifest = control / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            f"qualifier_sha256={'f' * 64}", f"qualifier_sha256={'0' * 64}"
        )
    )
    _seal(control)

    with pytest.raises(ValueError, match="equal causal settings"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_requires_sealed_qualification_artifact(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared = tmp_path / "lj75/shared/lj75-shared-0000"
    (shared / "qualification.json").unlink()
    _seal(shared)

    with pytest.raises(ValueError, match="qualification.json"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_requires_declared_causal_topologies(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared_manifest = tmp_path / "lj75/shared/lj75-shared-0000/run.manifest"
    shared_manifest.write_text(
        shared_manifest.read_text().replace(
            "catalog_topology=shared", "catalog_topology=private_per_replica"
        )
    )
    _seal(shared_manifest.parent)

    with pytest.raises(ValueError, match="catalog_topology=shared"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_resolved_config_digest_mismatch(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared = tmp_path / "lj75/shared/lj75-shared-0000"
    (shared / "resolved-config.json").write_bytes(b'{"population":11}\n')
    _seal(shared)

    with pytest.raises(ValueError, match="resolved_config_sha256"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_trace_from_the_wrong_arm(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared_traces = tmp_path / "lj75/shared/lj75-shared-0000/traces"
    for replica, trace in enumerate(sorted(shared_traces.glob("replica-*.jsonl"))):
        _write_trace(trace, replica, [-396.0, -396.5], [5, 5], sharing=False)
    _seal(shared_traces.parent)

    with pytest.raises(ValueError, match="sharing mode"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_rpc_fallback_trace(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    shared = tmp_path / "lj75/shared/lj75-shared-0000"
    trace = shared / "traces/replica-0.jsonl"
    fallback = {
        "kind": "rpc_fallback",
        "replica": 0,
        "sequence": 3,
        "aggregate_charged": 10,
    }
    trace.write_text(trace.read_text() + json.dumps(fallback) + "\n")
    _seal(shared)

    with pytest.raises(ValueError, match="rpc_fallback"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_campaign_rejects_postseal_trace_mutation(tmp_path: Path) -> None:
    _write_completed_ensemble(tmp_path, "shared", terminal_budget=44)
    _write_completed_ensemble(tmp_path, "control", terminal_budget=44)
    trace = tmp_path / "lj75/shared/lj75-shared-0000/traces/replica-0.jsonl"
    trace.write_text(trace.read_text() + "\n")

    with pytest.raises(ValueError, match="digest mismatch"):
        analyze_campaign(tmp_path, "lj75", draws=100, seed=9)


def test_paired_posterior_keeps_discordant_ensemble_counts() -> None:
    shared = [
        EnsembleOutcome(True, 10, 40),
        EnsembleOutcome(True, 20, 40),
        EnsembleOutcome(False, None, 40),
        EnsembleOutcome(False, None, 40),
    ]
    control = [
        EnsembleOutcome(False, None, 40),
        EnsembleOutcome(True, 30, 40),
        EnsembleOutcome(True, 25, 40),
        EnsembleOutcome(False, None, 40),
    ]

    summary = paired_posterior(shared, control, draws=20_000, seed=7)

    assert summary.counts == {
        "neither": 1,
        "shared_only": 1,
        "control_only": 1,
        "both": 1,
    }
    assert summary.mean_difference == pytest.approx(0.0, abs=0.015)
    assert summary.probability_shared_better == pytest.approx(0.5, abs=0.02)


def test_paired_posterior_rejects_unpaired_campaigns() -> None:
    with pytest.raises(ValueError, match="paired"):
        paired_posterior(
            [EnsembleOutcome(True, 10, 40)],
            [EnsembleOutcome(False, None, 40), EnsembleOutcome(True, 20, 40)],
        )
