import hashlib
from pathlib import Path

import pytest

from workflow.jcc.analyze_molslab import analyze_campaign


TARGETS = {
    "h2o2": -276.168547,
    "cuh2": -415.971529,
}
RESOLVED_CONFIG = b'{"population":10}\n'
RESOLVED_CONFIG_SHA256 = hashlib.sha256(RESOLVED_CONFIG).hexdigest()
RGPOT_SOURCE_COMMIT = "e823d04e94439b1b99bf678b65a5a2d589c9f048"
RGPOT_PIXI_LOCK_SHA256 = "a" * 64


def _seal(root: Path) -> None:
    records = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            records.append(f"{digest}  ./{path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(records))


def _write_ensemble(
    root: Path,
    arm: str,
    encounters: list[tuple[str, int]],
    *,
    aggregate_budget: int = 10_000,
    bank_slice: int = 500,
    soap_mode: str = "flexible",
    system: str = "h2o2",
    terminal_ok: bool = True,
) -> Path:
    target = TARGETS[system]
    ensemble = root / system / arm / f"{system}-{soap_mode}-{arm}-0000"
    workers = ensemble / "workers"
    workers.mkdir(parents=True)
    per_replica_budget = aggregate_budget // 4
    for replica, (status, charged) in enumerate(encounters):
        worker = workers / f"replica-{replica}"
        worker.mkdir()
        detail = (
            f"found charged={charged} hops=7"
            if status == "found"
            else (f"censored charged={charged}")
        )
        (worker / "stdout.log").write_text(
            "  capnp bank 127.0.0.1:40701 (informer; walk continues if it drops)\n"
            f"  seed {replica}: best -276.0 eV  hops 7  "
            f"charged {per_replica_budget}  converged 2/3  arm {arm}\n"
            f"    encounter target={target:.8f} {detail}\n"
        )
        (worker / "stderr.log").write_text("")
    topology = "shared" if arm == "shared" else "private_per_replica"
    manifest = [
                "campaign=jcc-test",
                f"system={system}",
                f"arm={arm}",
                f"soap_mode={soap_mode}",
                f"requested_options=soap_mode={soap_mode},sharing={arm}",
                f"ensemble={system}-{soap_mode}-{arm}-0000",
                "replicas=4",
                f"per_replica_budget={per_replica_budget}",
                f"aggregate_budget={aggregate_budget}",
                "seed_base=0",
                f"target_energy={target}",
                "target_tolerance=0.001",
                "bank_capacity=30",
                f"bank_slice={bank_slice}",
                f"bank_topology={topology}",
                "bank_sync=charged_slices",
                "bank_sync_interval=1",
                "source_commit=171ca62f14387fb67a6a9358d603beca46ee5f85",
                f"rgpot_source_commit={RGPOT_SOURCE_COMMIT}",
                f"rgpot_pixi_lock_sha256={RGPOT_PIXI_LOCK_SHA256}",
                f"resolved_config_sha256={RESOLVED_CONFIG_SHA256}",
                f"binary_sha256={'b' * 64}",
                f"engine_sha256={'c' * 64}",
                f"runner_sha256={'d' * 64}",
                f"server_sha256={'e' * 64}",
                f"peek_sha256={'f' * 64}",
    ]
    if system == "cuh2":
        manifest.append(f"input_sha256={'1' * 64}")
    (ensemble / "run.manifest").write_text("\n".join(manifest) + "\n")
    (ensemble / "resolved-config.json").write_bytes(RESOLVED_CONFIG)
    if terminal_ok:
        (ensemble / "TERMINAL_OK").touch()
    _seal(ensemble)
    return ensemble


def test_molecular_campaign_maps_local_hits_to_common_slice_boundaries(
    tmp_path: Path,
) -> None:
    _write_ensemble(
        tmp_path,
        "shared",
        [("found", 501), ("found", 120), ("censored", 2500), ("censored", 2500)],
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )

    summary = analyze_campaign(
        tmp_path, "h2o2", soap_mode="flexible", draws=200, seed=11
    )

    assert summary["soap_mode"] == "flexible"
    assert summary["shared"] == [
        {"hit": True, "first_encounter_charged": 2000, "terminal_charged": 10_000}
    ]
    assert summary["control"] == [
        {"hit": False, "first_encounter_charged": None, "terminal_charged": 10_000}
    ]
    assert summary["paired_posterior"]["counts"] == {
        "neither": 0,
        "shared_only": 1,
        "control_only": 0,
        "both": 0,
    }
    assert summary["posterior_draws"] == 200
    assert summary["posterior_seed"] == 11
    assert summary["paired_causal_clocks"]["0000"] == {
        "per_replica_budget": 2500,
        "aggregate_budget": 10_000,
        "bank_slice": 500,
        "bank_sync_interval": 1,
        "seed_base": 0,
        "bank_capacity": 30,
        "target_tolerance": 0.001,
        "source_commit": "171ca62f14387fb67a6a9358d603beca46ee5f85",
        "rgpot_source_commit": RGPOT_SOURCE_COMMIT,
        "rgpot_pixi_lock_sha256": RGPOT_PIXI_LOCK_SHA256,
        "resolved_config_sha256": RESOLVED_CONFIG_SHA256,
        "binary_sha256": "b" * 64,
        "engine_sha256": "c" * 64,
        "runner_sha256": "d" * 64,
        "server_sha256": "e" * 64,
        "peek_sha256": "f" * 64,
        "input_sha256": None,
    }


def test_molecular_campaign_requires_completed_causal_topologies(
    tmp_path: Path,
) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    manifest = shared / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            "bank_topology=shared", "bank_topology=private_per_replica"
        )
    )
    _seal(shared)

    with pytest.raises(ValueError, match="bank_topology=shared"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_requires_equal_paired_clocks(tmp_path: Path) -> None:
    _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
        bank_slice=250,
    )

    with pytest.raises(ValueError, match="equal budgets and bank slices"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_requires_declared_target_tolerance(tmp_path: Path) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    manifest = shared / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            "target_tolerance=0.001", "target_tolerance=0.01"
        )
    )
    _seal(shared)

    with pytest.raises(ValueError, match="target_tolerance"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_requires_equal_engine_artifacts(tmp_path: Path) -> None:
    _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    control = _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    manifest = control / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            f"engine_sha256={'c' * 64}", f"engine_sha256={'0' * 64}"
        )
    )
    _seal(control)

    with pytest.raises(ValueError, match="equal budgets and bank slices"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_requires_valid_rgpot_source_provenance(
    tmp_path: Path,
) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    manifest = shared / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            f"rgpot_source_commit={RGPOT_SOURCE_COMMIT}",
            "rgpot_source_commit=invalid",
        )
    )
    _seal(shared)

    with pytest.raises(ValueError, match="rgpot_source_commit"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_requires_equal_rgpot_lockfiles(tmp_path: Path) -> None:
    _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    control = _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    manifest = control / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            f"rgpot_pixi_lock_sha256={RGPOT_PIXI_LOCK_SHA256}",
            f"rgpot_pixi_lock_sha256={'0' * 64}",
        )
    )
    _seal(control)

    with pytest.raises(ValueError, match="equal budgets and bank slices"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_slab_campaign_requires_equal_input_artifacts(tmp_path: Path) -> None:
    _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
        system="cuh2",
    )
    control = _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
        system="cuh2",
    )
    manifest = control / "run.manifest"
    manifest.write_text(
        manifest.read_text().replace(
            f"input_sha256={'1' * 64}", f"input_sha256={'2' * 64}"
        )
    )
    _seal(control)

    with pytest.raises(ValueError, match="equal budgets and bank slices"):
        analyze_campaign(tmp_path, "cuh2", soap_mode="flexible", draws=100)


def test_molecular_campaign_rejects_resolved_config_digest_mismatch(
    tmp_path: Path,
) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    (shared / "resolved-config.json").write_bytes(b'{"population":11}\n')
    _seal(shared)

    with pytest.raises(ValueError, match="resolved_config_sha256"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_rejects_bad_worker_accounting(tmp_path: Path) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    output = shared / "workers/replica-2/stdout.log"
    output.write_text(output.read_text().replace("charged 2500", "charged 2499", 1))
    _seal(shared)

    with pytest.raises(ValueError, match="terminal charge 2500"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_rejects_transport_fallback(tmp_path: Path) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    output = shared / "workers/replica-2/stdout.log"
    output.write_text(
        output.read_text()
        + "  bank 127.0.0.1:40701 down (connection refused); own walk\n"
    )
    _seal(shared)

    with pytest.raises(ValueError, match="own walk"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)


def test_molecular_campaign_rejects_postseal_worker_mutation(tmp_path: Path) -> None:
    shared = _write_ensemble(
        tmp_path,
        "shared",
        [("censored", 2500)] * 4,
    )
    _write_ensemble(
        tmp_path,
        "control",
        [("censored", 2500)] * 4,
    )
    output = shared / "workers/replica-0/stdout.log"
    output.write_text(output.read_text() + "\n")

    with pytest.raises(ValueError, match="digest mismatch"):
        analyze_campaign(tmp_path, "h2o2", soap_mode="flexible", draws=100)
