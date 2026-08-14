#!/usr/bin/env python3
"""Materialize fixed descriptor-census radii from development-pool evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping

try:
    import yaml
except ModuleNotFoundError:
    yaml = None


class CalibrationFailure(ValueError):
    """A calibration input violates the archived artifact contract."""


def _mapping(value: Any, context: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise CalibrationFailure(f"{context} must be a mapping")
    return value


def _signature_digest(value: Any, context: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise CalibrationFailure(f"{context} signature must contain 64 hexadecimal digits")
    try:
        bytes.fromhex(value)
    except ValueError as error:
        raise CalibrationFailure(f"{context} signature must be hexadecimal") from error
    return value.lower()


def _canonical_schema(value: Any, context: str) -> dict[str, Any]:
    schema = dict(_mapping(value, f"{context} descriptor schema"))
    required = {"schema", "version", "hyperparameters", "species_channels"}
    if set(schema) != required:
        raise CalibrationFailure(
            f"{context} descriptor schema fields must be {sorted(required)}"
        )
    if not isinstance(schema["schema"], str) or not schema["schema"]:
        raise CalibrationFailure(f"{context} descriptor schema name must be nonempty")
    if not isinstance(schema["version"], int) or isinstance(schema["version"], bool):
        raise CalibrationFailure(f"{context} descriptor schema version must be an integer")
    hyperparameters = _mapping(
        schema["hyperparameters"], f"{context} descriptor hyperparameters"
    )
    if not all(isinstance(key, str) and isinstance(value, str) for key, value in hyperparameters.items()):
        raise CalibrationFailure(
            f"{context} descriptor hyperparameters must map strings to strings"
        )
    channels = schema["species_channels"]
    if not isinstance(channels, list) or not all(
        isinstance(channel, int) and not isinstance(channel, bool) and channel > 0
        for channel in channels
    ):
        raise CalibrationFailure(f"{context} species channels must be positive integers")
    schema["hyperparameters"] = dict(sorted(hyperparameters.items()))
    schema["species_channels"] = list(channels)
    return schema


def calibrate_records(
    *,
    records: Iterable[Mapping[str, Any]],
    expected_signature: str,
    expected_schema: Mapping[str, Any],
    minimum_pairs: int,
    quantile: float,
    quantile_method: str,
    source_policy: str,
) -> dict[str, Any]:
    """Validate raw same-minimum pairs and return one canonical artifact."""
    expected_signature = _signature_digest(expected_signature, "expected")
    schema = _canonical_schema(expected_schema, "expected")
    if minimum_pairs < 100:
        raise CalibrationFailure("minimum pair count must be at least 100")
    if quantile != 0.99:
        raise CalibrationFailure("production census quantile must equal 0.99")
    if quantile_method != "nearest-rank-v1":
        raise CalibrationFailure("quantile method must be nearest-rank-v1")
    if source_policy != "seeded-random-cluster-quench-v1":
        raise CalibrationFailure(
            "calibration source policy must be seeded-random-cluster-quench-v1"
        )

    required = {
        "pair_id",
        "left_configuration_id",
        "right_configuration_id",
        "left_minimum_id",
        "right_minimum_id",
        "left_seed",
        "right_seed",
        "perturbation_sigma",
        "left_quench_evaluations",
        "right_quench_evaluations",
        "left_energy",
        "right_energy",
        "left_gradient_norm",
        "right_gradient_norm",
        "left_ira_distance",
        "right_ira_distance",
        "signature_digest",
        "descriptor_schema",
        "distance",
    }
    canonical: list[dict[str, Any]] = []
    pair_ids: set[str] = set()
    for index, raw in enumerate(records):
        row = dict(_mapping(raw, f"record {index}"))
        if set(row) != required:
            raise CalibrationFailure(
                f"record {index} fields must be {sorted(required)}"
            )
        pair_id = row["pair_id"]
        if not isinstance(pair_id, str) or not pair_id:
            raise CalibrationFailure(f"record {index} pair identity must be nonempty")
        if pair_id in pair_ids:
            raise CalibrationFailure(f"pair identity {pair_id} is duplicated")
        pair_ids.add(pair_id)
        for field in (
            "left_configuration_id",
            "right_configuration_id",
            "left_minimum_id",
            "right_minimum_id",
        ):
            if not isinstance(row[field], str) or not row[field]:
                raise CalibrationFailure(f"pair {pair_id} {field} must be nonempty")
        if _signature_digest(row["signature_digest"], f"pair {pair_id}") != expected_signature:
            raise CalibrationFailure(f"pair {pair_id} signature does not match the system")
        if _canonical_schema(row["descriptor_schema"], f"pair {pair_id}") != schema:
            raise CalibrationFailure(f"pair {pair_id} descriptor schema does not match")
        if row["left_minimum_id"] != row["right_minimum_id"]:
            raise CalibrationFailure(f"pair {pair_id} does not share an exact minimum")
        seeds = (row["left_seed"], row["right_seed"])
        if any(
            isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
            for seed in seeds
        ):
            raise CalibrationFailure(f"pair {pair_id} seeds must be nonnegative integers")
        if seeds[0] == seeds[1]:
            raise CalibrationFailure(f"pair {pair_id} perturbations must be independent")
        sigma = row["perturbation_sigma"]
        if (
            isinstance(sigma, bool)
            or not isinstance(sigma, (int, float))
            or not math.isfinite(float(sigma))
            or float(sigma) <= 0.0
        ):
            raise CalibrationFailure(f"pair {pair_id} perturbation sigma must be finite and positive")
        for field in ("left_quench_evaluations", "right_quench_evaluations"):
            value = row[field]
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise CalibrationFailure(f"pair {pair_id} quench evaluations must be positive integers")
        for field in (
            "left_energy",
            "right_energy",
            "left_gradient_norm",
            "right_gradient_norm",
            "left_ira_distance",
            "right_ira_distance",
        ):
            value = row[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
            ):
                raise CalibrationFailure(f"pair {pair_id} {field} must be finite")
        for field in (
            "left_gradient_norm",
            "right_gradient_norm",
            "left_ira_distance",
            "right_ira_distance",
        ):
            if float(row[field]) < 0.0:
                raise CalibrationFailure(f"pair {pair_id} {field} cannot be negative")
        distance = row["distance"]
        if isinstance(distance, bool) or not isinstance(distance, (int, float)):
            raise CalibrationFailure(f"pair {pair_id} distance must be numeric")
        distance = float(distance)
        if not math.isfinite(distance):
            raise CalibrationFailure(f"pair {pair_id} distance must be finite")
        if distance < 0.0:
            raise CalibrationFailure(f"pair {pair_id} distance cannot be negative")
        row["signature_digest"] = expected_signature
        row["descriptor_schema"] = schema
        row["distance"] = distance
        canonical.append(row)

    if len(canonical) < minimum_pairs:
        raise CalibrationFailure(
            f"calibration has {len(canonical)} pairs, requires at least {minimum_pairs}"
        )
    ranked = sorted(canonical, key=lambda row: (row["distance"], row["pair_id"]))
    rank = math.ceil(quantile * len(ranked))
    canonical.sort(key=lambda row: row["pair_id"])
    canonical_source = "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
        for row in canonical
    ).encode("utf-8")
    return {
        "artifact_schema_version": 1,
        "signature_digest": expected_signature,
        "source_sha256": hashlib.sha256(canonical_source).hexdigest(),
        "descriptor_schema": schema,
        "quantile": quantile,
        "quantile_method": quantile_method,
        "source_policy": source_policy,
        "sample_count": len(canonical),
        "census_radius": ranked[rank - 1]["distance"],
        "pairs": canonical,
    }


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CalibrationFailure(f"cannot read JSON {path}: {error}") from error


def _read_jsonl(path: Path) -> list[Mapping[str, Any]]:
    rows: list[Mapping[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    rows.append(_mapping(json.loads(line), f"{path}:{line_number}"))
                except json.JSONDecodeError as error:
                    raise CalibrationFailure(
                        f"invalid JSON at {path}:{line_number}: {error}"
                    ) from error
    except OSError as error:
        raise CalibrationFailure(f"cannot read calibration pool {path}: {error}") from error
    return rows


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    except OSError as error:
        raise CalibrationFailure(f"cannot hash calibration pool {path}: {error}") from error
    return digest.hexdigest()


def _resolve(base: Path, value: Any, context: str) -> Path:
    if not isinstance(value, str) or not value:
        raise CalibrationFailure(f"{context} path must be nonempty")
    path = Path(value)
    return path if path.is_absolute() else base / path


def _write_json(path: Path, artifact: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(artifact, indent=2, sort_keys=True, allow_nan=False) + "\n"
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
        Path(temporary).replace(path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def run_config(config_path: Path) -> list[Path]:
    """Materialize every system declared by one calibration configuration."""
    config_path = config_path.resolve()
    try:
        text = config_path.read_text(encoding="utf-8")
        if config_path.suffix == ".json":
            raw_config = json.loads(text)
        else:
            if yaml is None:
                raise CalibrationFailure(
                    "PyYAML is required for non-JSON calibration configurations"
                )
            raw_config = yaml.safe_load(text)
        config = _mapping(raw_config, "configuration")
    except (OSError, json.JSONDecodeError) as error:
        raise CalibrationFailure(f"cannot read configuration {config_path}: {error}") from error
    except Exception as error:
        if yaml is not None and isinstance(error, yaml.YAMLError):
            raise CalibrationFailure(
                f"cannot read configuration {config_path}: {error}"
            ) from error
        raise
    if config.get("schema_version") != 1:
        raise CalibrationFailure("configuration schema_version must equal 1")
    quantile = config.get("quantile")
    method = config.get("quantile_method")
    minimum_pairs = config.get("minimum_pairs")
    if not isinstance(minimum_pairs, int) or isinstance(minimum_pairs, bool):
        raise CalibrationFailure("minimum_pairs must be an integer")
    systems = config.get("systems")
    if not isinstance(systems, list) or not systems:
        raise CalibrationFailure("configuration must declare at least one system")

    written: list[Path] = []
    names: set[str] = set()
    signatures: set[str] = set()
    base = config_path.parent
    for index, raw_system in enumerate(systems):
        system = _mapping(raw_system, f"system {index}")
        name = system.get("name")
        if not isinstance(name, str) or not name or name in names:
            raise CalibrationFailure(f"system {index} name must be unique and nonempty")
        names.add(name)
        if "signature_manifest" in system:
            manifest_path = _resolve(
                base, system["signature_manifest"], f"system {name} signature manifest"
            )
            manifest = _mapping(_read_json(manifest_path), f"system {name} signature manifest")
            signature = manifest.get("signature_digest")
            schema = manifest.get("descriptor_schema")
            source_policy = manifest.get("source_policy")
        else:
            signature = system.get("signature_digest")
            schema = system.get("descriptor_schema")
            source_policy = system.get("source_policy")
        signature = _signature_digest(signature, f"system {name}")
        if signature in signatures:
            raise CalibrationFailure(f"system signature {signature} is declared more than once")
        signatures.add(signature)
        source = system.get("input")
        pool_path = _resolve(base, source, f"system {name} input")
        output_path = _resolve(base, system.get("output"), f"system {name} output")
        artifact = calibrate_records(
            records=_read_jsonl(pool_path),
            expected_signature=signature,
            expected_schema=_mapping(schema, f"system {name} descriptor schema"),
            minimum_pairs=minimum_pairs,
            quantile=quantile,
            quantile_method=method,
            source_policy=source_policy,
        )
        artifact["system"] = name
        artifact["source"] = source
        artifact["source_sha256"] = _sha256(pool_path)
        _write_json(output_path, artifact)
        written.append(output_path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    arguments = parser.parse_args()
    for output in run_config(arguments.config):
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
