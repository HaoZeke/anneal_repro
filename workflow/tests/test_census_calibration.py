import json
import hashlib
from pathlib import Path

import pytest
import yaml

from workflow.jcc.analyze_hard_lj import REFERENCES
from workflow.jcc.calibrate_census import CalibrationFailure, calibrate_records, run_config
from workflow.jcc.qualify_census_calibration import main as qualify_calibration
from workflow.jcc.read_census_radius import validated_radius


SIGNATURE = "41" * 32
SCHEMA = {
    "schema": "multiscale-soap-mean",
    "version": 3,
    "hyperparameters": {
        "cutoffs": "2.5,3.5,5.0 sigma",
        "normalization": "block-l2",
    },
    "species_channels": [18],
}


def test_calibration_configs_cover_every_hard_lj_reference() -> None:
    root = Path(__file__).parents[2]
    json_config = json.loads(
        (root / "config/jcc/census_calibration.json").read_text(encoding="utf-8")
    )
    yaml_config = yaml.safe_load(
        (root / "config/jcc/census_calibration.yaml").read_text(encoding="utf-8")
    )
    expected = list(REFERENCES)

    assert [system["name"] for system in json_config["systems"]] == expected
    assert [system["name"] for system in yaml_config["systems"]] == expected


def records(signature: str = SIGNATURE) -> list[dict]:
    return [
        {
            "pair_id": f"pair-{index:03}",
            "left_configuration_id": f"perturb-{index:03}-a",
            "right_configuration_id": f"perturb-{index:03}-b",
            "left_minimum_id": f"minimum-{index % 7:02}",
            "right_minimum_id": f"minimum-{index % 7:02}",
            "left_seed": 2 * index,
            "right_seed": 2 * index + 1,
            "perturbation_sigma": 0.01,
            "left_quench_evaluations": 31,
            "right_quench_evaluations": 29,
            "left_energy": -397.492331,
            "right_energy": -397.492331 + 1e-9,
            "left_gradient_norm": 8e-7,
            "right_gradient_norm": 9e-7,
            "left_ira_distance": 2e-6,
            "right_ira_distance": 3e-6,
            "signature_digest": signature,
            "descriptor_schema": SCHEMA,
            "distance": float(index + 1),
        }
        for index in range(100)
    ]


def test_driver_matches_the_library_nearest_rank_artifact() -> None:
    shuffled = records()
    shuffled.reverse()

    artifact = calibrate_records(
        records=shuffled,
        expected_signature=SIGNATURE,
        expected_schema=SCHEMA,
        minimum_pairs=100,
        quantile=0.99,
        quantile_method="nearest-rank-v1",
        source_policy="seeded-random-cluster-quench-v1",
    )

    assert artifact["signature_digest"] == SIGNATURE
    assert artifact["descriptor_schema"] == SCHEMA
    assert artifact["quantile"] == 0.99
    assert artifact["quantile_method"] == "nearest-rank-v1"
    assert artifact["sample_count"] == 100
    assert artifact["census_radius"] == 99.0
    assert [row["pair_id"] for row in artifact["pairs"]] == sorted(
        row["pair_id"] for row in shuffled
    )


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda rows: rows[17].update(signature_digest="99" * 32), "signature"),
        (lambda rows: rows[23].update(right_minimum_id="minimum-foreign"), "minimum"),
        (lambda rows: rows[31].update(distance=float("nan")), "finite"),
        (lambda rows: rows[32].update(distance=-0.1), "negative"),
        (lambda rows: rows[33].update(right_seed=rows[33]["left_seed"]), "independent"),
        (lambda rows: rows[34].update(left_quench_evaluations=0), "evaluations"),
        (lambda rows: rows[35].update(right_gradient_norm=float("inf")), "finite"),
    ],
)
def test_invalid_development_pairs_are_rejected(mutation, message: str) -> None:
    pool = records()
    mutation(pool)

    with pytest.raises(CalibrationFailure, match=message):
        calibrate_records(
            records=pool,
            expected_signature=SIGNATURE,
            expected_schema=SCHEMA,
            minimum_pairs=100,
            quantile=0.99,
            quantile_method="nearest-rank-v1",
            source_policy="seeded-random-cluster-quench-v1",
        )


def test_config_materializes_one_artifact_per_declared_signature(tmp_path: Path) -> None:
    pool = tmp_path / "lj75-pairs.jsonl"
    pool.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in records()),
        encoding="utf-8",
    )
    output = tmp_path / "lj75-calibration.json"
    config = tmp_path / "calibration.json"
    config.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "quantile": 0.99,
                "quantile_method": "nearest-rank-v1",
                "minimum_pairs": 100,
                "systems": [
                    {
                        "name": "lj75",
                        "signature_digest": SIGNATURE,
                        "input": pool.name,
                        "output": output.name,
                        "descriptor_schema": SCHEMA,
                        "source_policy": "seeded-random-cluster-quench-v1",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    written = run_config(config)

    assert written == [output]
    artifact = json.loads(output.read_text(encoding="utf-8"))
    assert artifact["system"] == "lj75"
    assert artifact["census_radius"] == 99.0
    assert artifact["source"] == pool.name
    assert artifact["source_sha256"] == hashlib.sha256(pool.read_bytes()).hexdigest()


def test_qualification_writes_portable_calibration_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pairs = tmp_path / "development/jcc/census_pairs/lj75.jsonl"
    signature = tmp_path / "development/jcc/signatures/lj75.json"
    pairs.parent.mkdir(parents=True)
    signature.parent.mkdir(parents=True)
    pairs.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in records()),
        encoding="utf-8",
    )
    signature.write_text(
        json.dumps(
            {
                "signature_digest": SIGNATURE,
                "descriptor_schema": SCHEMA,
                "source_policy": "seeded-random-cluster-quench-v1",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "sys.argv", ["qualify_census_calibration.py", str(tmp_path), "75"]
    )

    assert qualify_calibration() == 0

    config = json.loads(
        (tmp_path / "config/jcc/census_calibration_lj75.json").read_text(
            encoding="utf-8"
        )
    )
    system = config["systems"][0]
    assert system["signature_manifest"] == (
        "../../development/jcc/signatures/lj75.json"
    )
    assert system["input"] == "../../development/jcc/census_pairs/lj75.jsonl"
    assert system["output"] == "../../results_jcc/calibration/lj75.json"
    artifact = json.loads(
        (tmp_path / "results_jcc/calibration/lj75.json").read_text(encoding="utf-8")
    )
    assert artifact["source"] == "../../development/jcc/census_pairs/lj75.jsonl"


def test_submission_radius_requires_a_complete_calibration_artifact() -> None:
    artifact = calibrate_records(
        records=records(),
        expected_signature=SIGNATURE,
        expected_schema=SCHEMA,
        minimum_pairs=100,
        quantile=0.99,
        quantile_method="nearest-rank-v1",
        source_policy="seeded-random-cluster-quench-v1",
    )
    assert validated_radius(artifact) == 99.0

    artifact["sample_count"] = 99
    with pytest.raises(ValueError, match="sample count"):
        validated_radius(artifact)


def test_submission_rejects_calibration_without_target_blind_source_policy() -> None:
    artifact = calibrate_records(
        records=records(),
        expected_signature=SIGNATURE,
        expected_schema=SCHEMA,
        minimum_pairs=100,
        quantile=0.99,
        quantile_method="nearest-rank-v1",
        source_policy="seeded-random-cluster-quench-v1",
    )

    artifact["source_policy"] = "published-reference-perturbation"
    with pytest.raises(ValueError, match="source policy"):
        validated_radius(artifact)
