from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile


ROOT = Path(__file__).parents[2]
SOURCE_DIR = ROOT / "campaign_sources"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_manifest(path: Path) -> dict[str, str]:
    return {
        line.split(maxsplit=1)[1]: line.split(maxsplit=1)[0]
        for line in path.read_text().splitlines()
        if line
    }


def _gitrepo_commit() -> str:
    for line in (ROOT / "anneal" / ".gitrepo").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("commit ="):
            return line.split("=", 1)[1].strip()
    raise AssertionError("anneal/.gitrepo has no commit")


def _frozen_base(metadata: dict[str, str], tmp_path: Path) -> Path:
    archive = SOURCE_DIR / metadata["frozen_base_archive"]
    assert _sha256(archive) == metadata["frozen_base_archive_sha256"]
    raw = subprocess.check_output(["zstd", "-d", "-c", str(archive)])
    extracted = tmp_path / "frozen-molslab-base"
    extracted.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as bundle:
        bundle.extractall(extracted, filter="data")
    return extracted


def test_hard_lj_source_is_reconstructible_from_vendored_source(tmp_path: Path) -> None:
    metadata = json.loads((SOURCE_DIR / "hard-lj-source.json").read_text())
    patch = SOURCE_DIR / metadata["patch"]
    base_manifest = SOURCE_DIR / metadata["base_sha256sums"]
    expected_manifest = SOURCE_DIR / metadata["target_sha256sums"]

    assert metadata["base_commit"] == "4e11d29b375fb31bbd50f9c396e9e3124e6075b2"
    assert metadata["target_commit"] == "6fb8179920b439f28b524c14d1b2606c00b0f934"
    assert _sha256(patch) == metadata["patch_sha256"]

    pin = _gitrepo_commit()
    if pin == metadata["base_commit"]:
        base_root = ROOT / "anneal"
    else:
        base_root = _frozen_base(metadata, tmp_path)

    reconstructed = tmp_path / "anneal-hard-lj"
    reconstructed.mkdir()
    base = _read_manifest(base_manifest)
    for name, digest in base.items():
        relative = Path(name)
        source = base_root / relative
        assert source.is_file()
        assert _sha256(source) == digest
        destination = reconstructed / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    subprocess.run(
        ["git", "apply", "--no-index", str(patch)],
        cwd=reconstructed,
        check=True,
    )

    actual = {
        path.relative_to(reconstructed).as_posix(): _sha256(path)
        for path in reconstructed.rglob("*")
        if path.is_file()
    }
    expected = _read_manifest(expected_manifest)
    assert actual == expected
