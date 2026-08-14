from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tomllib

import pytest


SCRIPT = Path(__file__).parents[1] / "scripts" / "package_archive.py"
PROJECT_ROOT = Path(__file__).parents[2]


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Archive Test",
        "GIT_AUTHOR_EMAIL": "archive@example.invalid",
        "GIT_COMMITTER_NAME": "Archive Test",
        "GIT_COMMITTER_EMAIL": "archive@example.invalid",
        # The fixtures distinguish a lightweight tag from an annotated one,
        # so the host configuration must not decide which object `git tag`
        # writes. A developer with tag.gpgSign set cannot create the
        # lightweight tag at all: git rejects it with "no tag message?".
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
    }
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        check=True,
        text=True,
        capture_output=True,
    )


def _tagged_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    repo.mkdir()
    _git(repo, "init", "--initial-branch=main")
    (repo / ".gitignore").write_text(".pytest_cache/\n*.tar.xz\n", encoding="utf-8")
    (repo / "README.org").write_text("reproducible\n", encoding="utf-8")
    (repo / "results_split").mkdir()
    (repo / "results_split" / "MANIFEST.txt").write_text(
        "sealed results\n", encoding="utf-8"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "test: create release tree")
    _git(repo, "tag", "-a", "v1.2.3", "-m", "anneal_repro v1.2.3")
    return repo


def _package(repo: Path, output_dir: Path, tag: str = "v1.2.3"):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--tag", tag, "--output-dir", str(output_dir)],
        cwd=repo,
        text=True,
        capture_output=True,
    )


def test_package_contains_only_the_tagged_tree(tmp_path: Path) -> None:
    repo = _tagged_repo(tmp_path)
    (repo / ".pytest_cache").mkdir()
    (repo / ".pytest_cache" / "state").write_text("transient\n", encoding="utf-8")
    (repo / "old.tar.xz").write_bytes(b"old archive")
    output_dir = tmp_path / "deposit"

    result = _package(repo, output_dir)

    assert result.returncode == 0, result.stderr
    archive = output_dir / "anneal_repro-v1.2.3.tar.xz"
    checksum = output_dir / "anneal_repro-v1.2.3.tar.xz.sha256"
    assert archive.is_file()
    assert checksum.is_file()
    with tarfile.open(archive, mode="r:xz") as bundle:
        assert sorted(bundle.getnames()) == [
            "anneal_repro-v1.2.3",
            "anneal_repro-v1.2.3/.gitignore",
            "anneal_repro-v1.2.3/README.org",
            "anneal_repro-v1.2.3/results_split",
            "anneal_repro-v1.2.3/results_split/MANIFEST.txt",
        ]
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert checksum.read_text(encoding="utf-8") == (
        f"{digest}  anneal_repro-v1.2.3.tar.xz\n"
    )


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("dirty", "working tree is not clean"),
        ("lightweight", "annotated tag"),
        ("moved_head", "does not identify HEAD"),
        ("branch", "annotated tag"),
        ("unsafe_tag", "semantic-version tag"),
    ],
)
def test_package_rejects_nonrelease_state(
    tmp_path: Path, mutation: str, expected: str
) -> None:
    repo = _tagged_repo(tmp_path)
    tag = "v1.2.3"
    if mutation == "dirty":
        (repo / "README.org").write_text("dirty\n", encoding="utf-8")
    elif mutation == "lightweight":
        _git(repo, "tag", "--delete", tag)
        _git(repo, "tag", tag)
    elif mutation == "moved_head":
        (repo / "second.txt").write_text("second\n", encoding="utf-8")
        _git(repo, "add", "second.txt")
        _git(repo, "commit", "-m", "test: move head")
    elif mutation == "branch":
        tag = "main"
    elif mutation == "unsafe_tag":
        _git(repo, "tag", "-a", "release_candidate", "-m", "unsafe tag")
        tag = "release_candidate"

    result = _package(repo, tmp_path / "deposit", tag)

    assert result.returncode != 0
    assert expected in result.stderr


def test_package_is_reproducible(tmp_path: Path) -> None:
    repo = _tagged_repo(tmp_path)
    first = tmp_path / "first"
    second = tmp_path / "second"

    first_result = _package(repo, first)
    second_result = _package(repo, second)

    assert first_result.returncode == 0, first_result.stderr
    assert second_result.returncode == 0, second_result.stderr
    assert (first / "anneal_repro-v1.2.3.tar.xz").read_bytes() == (
        second / "anneal_repro-v1.2.3.tar.xz"
    ).read_bytes()


def test_pixi_package_task_uses_the_release_tag_packager() -> None:
    config = tomllib.loads((PROJECT_ROOT / "pixi.toml").read_text(encoding="utf-8"))
    command = config["tasks"]["package-archive"]

    assert "workflow/scripts/validate_release_payload.py" in command
    assert "workflow/scripts/package_archive.py" in command
    assert "$ANNEAL_REPRO_RELEASE_TAG" in command
    assert "--output-dir dist" in command
    assert "date " not in command
