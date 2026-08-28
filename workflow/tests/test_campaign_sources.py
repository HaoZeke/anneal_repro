from __future__ import annotations

import hashlib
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


def test_hard_lj_source_is_reconstructible_without_git(tmp_path: Path) -> None:
    metadata = json.loads((SOURCE_DIR / "hard-lj-source.json").read_text())
    archive = SOURCE_DIR / metadata["base_archive"]
    patch = SOURCE_DIR / metadata["patch"]
    base_manifest = SOURCE_DIR / metadata["base_sha256sums"]
    expected_manifest = SOURCE_DIR / metadata["target_sha256sums"]

    assert metadata["base_commit"] == "4e11d29b375fb31bbd50f9c396e9e3124e6075b2"
    assert metadata["target_commit"] == "6fb8179920b439f28b524c14d1b2606c00b0f934"
    assert _sha256(archive) == metadata["base_archive_sha256"]
    assert _sha256(patch) == metadata["patch_sha256"]

    with tarfile.open(archive, "r:xz") as source_archive:
        members = source_archive.getmembers()
        assert members
        assert all(member.isfile() or member.isdir() for member in members)
        assert all(
            Path(member.name).parts[0] == "anneal-molslab-4e11d29"
            and not Path(member.name).is_absolute()
            and ".." not in Path(member.name).parts
            for member in members
        )
        source_archive.extractall(tmp_path, filter="data")

    base_source = tmp_path / "anneal-molslab-4e11d29"
    base = _read_manifest(base_manifest)
    actual_base = {
        path.relative_to(base_source).as_posix(): _sha256(path)
        for path in base_source.rglob("*")
        if path.is_file()
    }
    assert actual_base == base

    reconstructed = tmp_path / "anneal-hard-lj"
    shutil.copytree(base_source, reconstructed)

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
