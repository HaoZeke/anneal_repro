import json
from pathlib import Path

import pytest

from workflow.jcc.calibrate_census import CalibrationFailure, calibrate_records, run_config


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


def records(signature: str = SIGNATURE) -> list[dict]:
    return [
        {
            "pair_id": f"pair-{index:03}",
            "left_configuration_id": f"perturb-{index:03}-a",
            "right_configuration_id": f"perturb-{index:03}-b",
            "left_minimum_id": f"minimum-{index % 7:02}",
            "right_minimum_id": f"minimum-{index % 7:02}",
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
        )


def test_config_materializes_one_artifact_per_declared_signature(tmp_path: Path) -> None:
    pool = tmp_path / "lj75-pairs.jsonl"
    pool.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in records()),
        encoding="utf-8",
    )
    output = tmp_path / "lj75-calibration.json"
    config = tmp_path / "calibration.yaml"
    config.write_text(
        "\n".join(
            [
                "schema_version: 1",
                "quantile: 0.99",
                "quantile_method: nearest-rank-v1",
                "minimum_pairs: 100",
                "systems:",
                "  - name: lj75",
                f"    signature_digest: '{SIGNATURE}'",
                f"    input: '{pool}'",
                f"    output: '{output}'",
                "    descriptor_schema:",
                "      schema: multiscale-soap-mean",
                "      version: 3",
                "      hyperparameters:",
                "        cutoffs: '2.5,3.5,5.0 sigma'",
                "        normalization: block-l2",
                "      species_channels: [18]",
                "",
            ]
        ),
        encoding="utf-8",
    )

    written = run_config(config)

    assert written == [output]
    artifact = json.loads(output.read_text(encoding="utf-8"))
    assert artifact["system"] == "lj75"
    assert artifact["census_radius"] == 99.0
    assert artifact["source"] == str(pool)
