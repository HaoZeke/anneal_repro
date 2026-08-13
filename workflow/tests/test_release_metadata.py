from __future__ import annotations

import json
from pathlib import Path
import tomllib

import yaml


ROOT = Path(__file__).parents[2]
PAPER_TITLE = "anneal: A Library for Global Search from Energy and Forces"
CONCEPT_DOI = "10.5281/zenodo.20672620"


def test_release_metadata_identifies_one_jcc_package_version() -> None:
    zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    pixi = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
    readme = (ROOT / "README.org").read_text(encoding="utf-8")

    versions = {
        zenodo["version"],
        citation["version"],
        pixi["workspace"]["version"],
    }
    assert versions == {"1.0.0"}
    assert PAPER_TITLE in zenodo["description"]
    assert PAPER_TITLE in readme
    assert any(
        reference.get("type") == "article" and reference.get("title") == PAPER_TITLE
        for reference in citation["references"]
    )
    assert any(
        identifier.get("type") == "doi" and identifier.get("value") == CONCEPT_DOI
        for identifier in citation["identifiers"]
    )


def test_deposit_description_excludes_manuscript_and_correspondence() -> None:
    zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    description = zenodo["description"].lower()

    assert "manuscript" not in description
    assert "cover letter" not in description
    assert "reviewer" not in description
    assert "correspondence" not in description
