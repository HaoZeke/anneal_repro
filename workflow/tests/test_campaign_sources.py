from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).parents[2]
SOURCE_DIR = ROOT / "campaign_sources"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _tracked_vendored_paths() -> list[Path]:
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "anneal"],
        cwd=ROOT,
    )
    return [Path(item.decode()) for item in output.split(b"\0") if item]


def test_hard_lj_source_is_reconstructible_from_vendored_source(tmp_path: Path) -> None:
    metadata = json.loads((SOURCE_DIR / "hard-lj-source.json").read_text())
    patch = SOURCE_DIR / metadata["patch"]
    expected_manifest = SOURCE_DIR / metadata["target_sha256sums"]

    assert metadata["base_commit"] == "4e11d29b375fb31bbd50f9c396e9e3124e6075b2"
    assert metadata["target_commit"] == "6fb8179920b439f28b524c14d1b2606c00b0f934"
    assert _sha256(patch) == metadata["patch_sha256"]

    reconstructed = tmp_path / "anneal-hard-lj"
    reconstructed.mkdir()
    for tracked in _tracked_vendored_paths():
        relative = tracked.relative_to("anneal")
        if relative == Path(".gitrepo"):
            continue
        destination = reconstructed / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / tracked, destination)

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
    expected = {
        line.split(maxsplit=1)[1]: line.split(maxsplit=1)[0]
        for line in expected_manifest.read_text().splitlines()
        if line
    }
    assert actual == expected
