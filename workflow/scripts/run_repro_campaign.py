"""One campaign execution from a repro.yaml handoff.

A committed CSV is verified and sealed. A missing CSV is sealed as absent
when searches are not being launched. An analysis execution recomputes the
published summary. Nothing here invents a wall or an energy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import yaml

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
    return {
        line.split(maxsplit=1)[1]: line.split(maxsplit=1)[0]
        for line in text.splitlines()
        if line.strip()
    }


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
    seen: set[str] = set()
    rows = []
    missing = False
    for raw, expected in declared:
        if raw in seen:
            continue
        seen.add(raw)
        path = _resolve(args.handoff, raw)
        if path is None:
            missing = True
            rows.append({"path": raw, "present": False})
            continue
        digest = _sha256(path)
        recorded = sums.get(path.name)
        if recorded is None or recorded != digest:
            print(f"checksum mismatch for {path.name}", file=sys.stderr)
            return 2
        if expected is not None and expected != digest:
            print(f"csv_sha256 mismatch for {path.name}", file=sys.stderr)
            return 2
        rows.append({"path": path.name, "present": True, "sha256": digest})

    if missing and args.launch_searches == "true":
        print(
            f"{args.execution} has no committed CSV and the search binary is not in this tree",
            file=sys.stderr,
        )
        return 2
    (small_dir / "summary.json").write_text(
        json.dumps({"csvs": rows}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    if rows and not missing:
        status = "committed_csv_verified"
    elif not rows and not missing:
        status = "absent_from_handoff"
        missing = True
    else:
        status = "absent_from_handoff"
    _write_status(
        small_dir,
        {
            "best_energy": None,
            "csvs": rows,
            "execution": args.execution,
            "launched": False,
            "measurement": False,
            "status": status,
        },
    )
    _seal(small_dir, args, args.execution, "campaign")
    return 0


if __name__ == "__main__":
    sys.exit(main())
