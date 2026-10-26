"""One campaign execution from a repro.yaml handoff.

A committed CSV is verified and sealed. When the campaign locks hits, PAR-2,
and medians, those are recomputed from the CSV. A missing CSV is sealed as
absent when searches are not being launched. An analysis execution recomputes
the published summary. Nothing here invents a wall or an energy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import yaml

from workflow.scripts.board_stats import assert_board
from workflow.scripts.seal_job import job_fields, seal
from workflow.scripts.water_v7_summary import assert_matches_repro, summarize


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sums(handoff: Path) -> dict[str, str]:
    text = (handoff / "SHA256SUMS").read_text(encoding="utf-8")
    found = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        found[name] = digest
    return found


def _collect_csvs(node, found: list[tuple[str, str | None]]) -> None:
    if isinstance(node, dict):
        expected = node.get("csv_sha256")
        expected = expected if isinstance(expected, str) else None
        for key in ("csv", "csv_v7", "handoff_csv"):
            value = node.get(key)
            if isinstance(value, str):
                found.append((value, expected if key == "handoff_csv" else None))
        csvs = node.get("csvs")
        if isinstance(csvs, dict):
            for value in csvs.values():
                if isinstance(value, str):
                    found.append((value, None))
        for key, value in node.items():
            if key in {"csv", "csv_v7", "handoff_csv", "csvs", "csv_sha256"}:
                continue
            _collect_csvs(value, found)
    elif isinstance(node, list):
        for item in node:
            _collect_csvs(item, found)


def _resolve(handoff: Path, raw: str) -> Path | None:
    candidates = (handoff / raw, handoff / Path(raw).name)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _recorded(sums: dict[str, str], handoff: Path, raw: str, path: Path):
    rel = path.relative_to(handoff).as_posix()
    for key in (raw, rel):
        if key in sums:
            return key, sums[key]
    if "/" not in raw and path.name in sums:
        return path.name, sums[path.name]
    return None, None


def _jsonable(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    return value


def _write_status(small_dir: Path, payload: dict) -> None:
    (small_dir / "status.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _seal(small_dir: Path, args, system: str, method: str) -> None:
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.repro,
        seed=0,
        budget=0,
        system=system,
        method=method,
        mechanism="repro",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(small_dir, None, None, fields)


def _board_specs(campaign: dict) -> list[dict]:
    specs = [dict(item) for item in campaign.get("boards") or []]
    expect = campaign.get("expect")
    handoff_csv = campaign.get("handoff_csv")
    if isinstance(expect, dict) and isinstance(handoff_csv, str):
        specs.append({**expect, "csv": handoff_csv})
    return specs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repro", type=Path, required=True)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--execution", required=True)
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--launch-searches", choices=("true", "false"), required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    args = parser.parse_args()
    document = yaml.safe_load(args.repro.read_text(encoding="utf-8"))
    campaigns = {item["id"]: item for item in document["campaigns"]}
    for item in document.get("cited_by_the_water_rows") or []:
        campaigns[item["id"]] = item
    if args.execution not in campaigns:
        print(f"unknown execution {args.execution}", file=sys.stderr)
        return 2
    campaign = campaigns[args.execution]
    small_dir = args.small_dir
    small_dir.mkdir(parents=True, exist_ok=True)

    if campaign.get("kind") == "analysis":
        summary = summarize(args.handoff)
        assert_matches_repro(summary, document)
        (small_dir / "summary.json").write_text(
            json.dumps(_jsonable(summary), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        _write_status(
            small_dir,
            {
                "best_energy": None,
                "execution": args.execution,
                "launched": False,
                "measurement": True,
                "median_s": str(summary["median_s"]),
                "status": "reproduced",
                "summary": _jsonable(summary),
            },
        )
        _seal(small_dir, args, args.execution, "analysis")
        return 0

    sums = _sums(args.handoff)
    declared: list[tuple[str, str | None]] = []
    _collect_csvs(campaign, declared)
    for item in campaign.get("files") or []:
        declared.append((item["path"], item.get("sha256")))
    digest_map = campaign.get("digests") or {}
    seen: set[str] = set()
    rows = []
    missing = False
    for raw, expected in declared:
        if raw in seen:
            continue
        seen.add(raw)
        if expected is None:
            expected = digest_map.get(raw) or digest_map.get(Path(raw).name)
        path = _resolve(args.handoff, raw)
        if path is None:
            missing = True
            rows.append({"path": raw, "present": False})
            continue
        digest = _sha256(path)
        _key, recorded = _recorded(sums, args.handoff, raw, path)
        covered = False
        if recorded is not None:
            if recorded != digest:
                print(f"checksum mismatch for {raw}", file=sys.stderr)
                return 2
            covered = True
        if expected is not None:
            if expected != digest:
                print(f"declared sha256 mismatch for {raw}", file=sys.stderr)
                return 2
            covered = True
        if not covered:
            print(
                f"neither SHA256SUMS nor a declared sha256 covers {raw}",
                file=sys.stderr,
            )
            return 2
        rows.append(
            {
                "covered_by": "SHA256SUMS" if recorded is not None else "declared sha256",
                "path": path.relative_to(args.handoff).as_posix(),
                "present": True,
                "sha256": digest,
            }
        )

    if missing and args.launch_searches == "true":
        print(
            f"{args.execution} has no committed CSV and the search binary is not in this tree",
            file=sys.stderr,
        )
        return 2

    specs = _board_specs(campaign)
    board_rows = []
    if specs and not missing:
        for spec in specs:
            raw = spec["csv"]
            path = _resolve(args.handoff, raw)
            if path is None:
                print(f"board CSV is missing: {raw}", file=sys.stderr)
                return 2
            board_rows.append({"csv": raw, "summary": assert_board(path, spec)})

    present = [row for row in rows if row["present"]]
    if specs and not missing:
        status = "reproduced"
        measurement = True
    elif campaign.get("cli") and not any(row["path"].endswith(".csv") for row in present):
        status = "cli_recorded"
        measurement = False
    elif present and not missing:
        status = "committed_csv_verified"
        measurement = False
    else:
        status = "absent_from_handoff"
        measurement = False
        missing = True

    summary_payload = {"boards": _jsonable(board_rows), "csvs": rows}
    (small_dir / "summary.json").write_text(
        json.dumps(summary_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    payload = {
        "best_energy": None,
        "csvs": rows,
        "execution": args.execution,
        "launched": False,
        "measurement": measurement,
        "status": status,
    }
    if board_rows:
        payload["boards"] = _jsonable(board_rows)
    if campaign.get("cli"):
        payload["cli"] = _jsonable(campaign["cli"])
    if any(row.get("covered_by") == "declared sha256" for row in present):
        payload["manifest_note"] = (
            "handoff SHA256SUMS does not list every file; the declared sha256 covers the rest"
        )
    _write_status(small_dir, payload)
    _seal(small_dir, args, args.execution, "campaign")
    return 0


if __name__ == "__main__":
    sys.exit(main())
