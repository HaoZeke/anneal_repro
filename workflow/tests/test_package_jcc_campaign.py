from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tarfile

import pytest

from workflow.jcc.package_campaign import CampaignPackageError, package_campaign
from workflow.tests.test_hard_lj_analysis import _write_completed_ensemble
from workflow.tests.test_molslab_analysis import _write_ensemble


def test_packages_validated_hard_lj_evidence_deterministically(tmp_path: Path) -> None:
    campaign = tmp_path / "campaign"
    _write_completed_ensemble(campaign, "shared", terminal_budget=44)
    _write_completed_ensemble(campaign, "control", terminal_budget=44)
    (campaign / "lj98").mkdir()
    first = tmp_path / "first"
    second = tmp_path / "second"

    first_paths = package_campaign(
        campaign, "lj75", first, draws=100, seed=9
    )
    second_paths = package_campaign(
        campaign, "lj75", second, draws=100, seed=9
    )

    archive, summary_path, checksum_path = first_paths
    assert archive.name == "lj75-campaign.tar.xz"
    assert summary_path.name == "lj75-paired.json"
    assert checksum_path.name == "lj75-campaign.tar.xz.sha256"
    assert archive.read_bytes() == second_paths[0].read_bytes()
    assert summary_path.read_bytes() == second_paths[1].read_bytes()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["system"] == "lj75"
    assert summary["ensemble_indices"] == ["0000"]
    with tarfile.open(archive, mode="r:xz") as bundle:
        names = bundle.getnames()
        assert names[0] == "lj75"
        assert "lj75/shared/lj75-shared-0000/TERMINAL_OK" in names
        assert "lj75/control/lj75-control-0000/SHA256SUMS" in names
        assert not any(name.startswith("lj98/") for name in names)
        assert all(member.mtime == 0 for member in bundle.getmembers())
        assert all(member.uid == 0 and member.gid == 0 for member in bundle.getmembers())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert checksum_path.read_text(encoding="utf-8") == (
        f"{digest}  lj75-campaign.tar.xz\n"
    )


def test_packages_validated_molecular_evidence(tmp_path: Path) -> None:
    campaign = tmp_path / "campaign"
    _write_ensemble(campaign, "shared", [("censored", 2500)] * 4)
    _write_ensemble(campaign, "control", [("censored", 2500)] * 4)

    archive, summary_path, _checksum = package_campaign(
        campaign,
        "h2o2",
        tmp_path / "output",
        soap_mode="flexible",
        draws=100,
        seed=11,
    )

    assert archive.is_file()
    assert archive.name == "h2o2-flexible-campaign.tar.xz"
    assert summary_path.name == "h2o2-flexible-paired.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["system"] == "h2o2"
    assert summary["soap_mode"] == "flexible"
    assert summary["paired_posterior"]["counts"]["neither"] == 1
    with tarfile.open(archive, mode="r:xz") as bundle:
        assert "h2o2/shared/h2o2-flexible-shared-0000/TERMINAL_OK" in bundle.getnames()


def test_refuses_to_overwrite_a_campaign_package(tmp_path: Path) -> None:
    campaign = tmp_path / "campaign"
    _write_completed_ensemble(campaign, "shared", terminal_budget=44)
    _write_completed_ensemble(campaign, "control", terminal_budget=44)
    output = tmp_path / "output"
    package_campaign(campaign, "lj75", output, draws=10)

    with pytest.raises(CampaignPackageError, match="refusing to overwrite"):
        package_campaign(campaign, "lj75", output, draws=10)


def test_rejects_unknown_campaign_system(tmp_path: Path) -> None:
    with pytest.raises(CampaignPackageError, match="unknown campaign system"):
        package_campaign(tmp_path, "lj13", tmp_path / "output", draws=10)
