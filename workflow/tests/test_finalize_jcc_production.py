from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tarfile

import pytest

from workflow.jcc.artifact_integrity import verify_sha256s
from workflow.jcc.finalize_production import (
    ENSEMBLE_COUNTS,
    ProductionSealError,
    main,
    seal_production,
    validate_sealed_production,
)
from workflow.jcc.package_campaign import package_campaign
from workflow.jcc.package_production import package_production
from workflow.tests.test_hard_lj_analysis import _write_completed_ensemble
from workflow.tests.test_molslab_analysis import _write_ensemble


SYSTEMS = ("lj75", "h2o2-flexible")
COUNTS = {"lj75": 1, "h2o2-flexible": 1}


def test_default_contract_requires_24_ensembles_for_every_variant() -> None:
    assert set(ENSEMBLE_COUNTS.values()) == {24}


def test_cli_uses_the_24_ensemble_production_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    observed: dict[str, int] = {}

    def capture_counts(
        _root: Path,
        *,
        systems: tuple[str, ...],
        ensemble_counts: dict[str, int],
    ) -> tuple[Path, Path]:
        assert systems
        observed.update(ensemble_counts)
        return tmp_path / "TERMINAL_OK", tmp_path / "SHA256SUMS"

    monkeypatch.setattr(
        "workflow.jcc.finalize_production.seal_production", capture_counts
    )

    assert main([str(tmp_path)]) == 0
    assert set(observed.values()) == {24}


def _capsules(tmp_path: Path) -> Path:
    campaign = tmp_path / "campaign"
    production = tmp_path / "production"
    _write_completed_ensemble(campaign, "shared", terminal_budget=44)
    _write_completed_ensemble(campaign, "control", terminal_budget=44)
    _write_ensemble(campaign, "shared", [("censored", 2500)] * 4)
    _write_ensemble(campaign, "control", [("censored", 2500)] * 4)
    package_campaign(campaign, "lj75", production, draws=20, seed=3)
    package_campaign(
        campaign,
        "h2o2",
        production,
        soap_mode="flexible",
        draws=20,
        seed=3,
    )
    return production


def test_seals_a_revalidated_complete_production_set(tmp_path: Path) -> None:
    production = _capsules(tmp_path)

    marker, checksums = seal_production(
        production,
        systems=SYSTEMS,
        ensemble_counts=COUNTS,
    )

    assert marker.read_text(encoding="utf-8") == "sealed JCC production evidence\n"
    assert len(checksums.read_text(encoding="utf-8").splitlines()) == 7
    verify_sha256s(production)
    validate_sealed_production(
        production,
        systems=SYSTEMS,
        ensemble_counts=COUNTS,
    )
    with pytest.raises(ProductionSealError, match="already sealed"):
        seal_production(
            production,
            systems=SYSTEMS,
            ensemble_counts=COUNTS,
        )


def test_sealed_production_verification_rejects_unlisted_files(
    tmp_path: Path,
) -> None:
    production = _capsules(tmp_path)
    seal_production(production, systems=SYSTEMS, ensemble_counts=COUNTS)
    (production / "unlisted.txt").write_text("not sealed\n", encoding="utf-8")

    with pytest.raises(ProductionSealError, match="file set"):
        validate_sealed_production(
            production,
            systems=SYSTEMS,
            ensemble_counts=COUNTS,
        )


def test_rejects_a_summary_that_does_not_match_raw_evidence(tmp_path: Path) -> None:
    production = _capsules(tmp_path)
    summary_path = production / "lj75-paired.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["paired_posterior"]["counts"]["shared_only"] = 1
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    with pytest.raises(ProductionSealError, match="does not match raw evidence"):
        seal_production(
            production,
            systems=SYSTEMS,
            ensemble_counts=COUNTS,
        )


def test_rejects_an_incomplete_production_set(tmp_path: Path) -> None:
    production = _capsules(tmp_path)
    (production / "h2o2-flexible-campaign.tar.xz.sha256").unlink()

    with pytest.raises(ProductionSealError, match="file set"):
        seal_production(
            production,
            systems=SYSTEMS,
            ensemble_counts=COUNTS,
        )


def test_packages_the_sealed_production_set_deterministically(tmp_path: Path) -> None:
    production = _capsules(tmp_path)
    seal_production(production, systems=SYSTEMS, ensemble_counts=COUNTS)

    first = package_production(
        production,
        tmp_path / "first",
        systems=SYSTEMS,
        ensemble_counts=COUNTS,
    )
    second = package_production(
        production,
        tmp_path / "second",
        systems=SYSTEMS,
        ensemble_counts=COUNTS,
    )

    archive, checksum = first
    assert archive.read_bytes() == second[0].read_bytes()
    with tarfile.open(archive, mode="r:xz") as bundle:
        names = bundle.getnames()
        assert names[0] == "anneal-jcc-production"
        assert "anneal-jcc-production/TERMINAL_OK" in names
        assert "anneal-jcc-production/SHA256SUMS" in names
        assert all(member.mtime == 0 for member in bundle.getmembers())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert checksum.read_text(encoding="utf-8") == (
        f"{digest}  anneal-jcc-production.tar.xz\n"
    )


def test_packaging_reanalyzes_a_coherently_resealed_summary(tmp_path: Path) -> None:
    production = _capsules(tmp_path)
    seal_production(production, systems=SYSTEMS, ensemble_counts=COUNTS)
    summary_path = production / "lj75-paired.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["paired_posterior"]["counts"]["shared_only"] = 1
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

    checksums = production / "SHA256SUMS"
    records = checksums.read_text(encoding="utf-8").splitlines()
    replacement = f"{hashlib.sha256(summary_path.read_bytes()).hexdigest()}  ./lj75-paired.json"
    checksums.write_text(
        "\n".join(
            replacement if record.endswith("  ./lj75-paired.json") else record
            for record in records
        )
        + "\n",
        encoding="utf-8",
    )
    verify_sha256s(production)

    with pytest.raises(ProductionSealError, match="does not match raw evidence"):
        package_production(
            production,
            tmp_path / "deposit",
            systems=SYSTEMS,
            ensemble_counts=COUNTS,
        )
