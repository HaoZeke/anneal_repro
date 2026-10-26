"""Seal one campaign: summary, provenance, manifest, zstd archive, checksums."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

from workflow.jcc.artifact_integrity import verify_sha256s
from workflow.lj_csm.hardware import machine_record
from workflow.lj_csm.score import call_par2, median, wilson

TERMINAL_PAYLOAD = b"ok\n"
ANNEAL_FIELDS = (
    "best",
    "hit",
    "force_count",
    "force_to_hit",
    "config_digest",
    "reference",
    "tolerance",
    "path",
)
GMIN_FIELDS = (
    "best",
    "hit",
    "force_count",
    "force_to_hit",
    "reference",
    "tolerance",
    "path",
    "quenches",
    "return_code",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_csv(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise SystemExit(f"{path} should contain one data row, found {len(rows)}")
    return rows[0]


def _charged(row: dict[str, str]) -> float | None:
    if row["hit"] != "1":
        return None
    text = row["force_to_hit"]
    if text == "":
        raise SystemExit("hit row is missing force_to_hit")
    return float(text)


def _compare(
    ours: list[dict[str, str]],
    saddle_path: Path | None,
    key: str,
    fields: tuple[str, ...],
) -> dict[str, object]:
    if saddle_path is None:
        return {"compared": False, "scientific_mismatches": [], "budget_differences": []}
    with saddle_path.open(encoding="utf-8", newline="") as handle:
        saddle_rows = list(csv.DictReader(handle))
    saddle = {row[key]: row for row in saddle_rows}
    scientific = []
    budget = []
    for row in ours:
        other = saddle.get(row[key])
        if other is None:
            scientific.append({"seed": row[key], "field": key, "ours": row[key], "saddle": ""})
            continue
        if row["budget"] != other["budget"]:
            budget.append(
                {"seed": row[key], "ours": row["budget"], "saddle": other["budget"]}
            )
        for field in fields:
            if row[field] != other[field]:
                scientific.append(
                    {
                        "seed": row[key],
                        "field": field,
                        "ours": row[field],
                        "saddle": other[field],
                    }
                )
    missing = sorted(set(saddle) - {row[key] for row in ours}, key=int)
    for seed in missing:
        scientific.append({"seed": seed, "field": key, "ours": "", "saddle": seed})
    scientific.sort(key=lambda item: (int(item["seed"]), item["field"]))
    budget.sort(key=lambda item: int(item["seed"]))
    saddle_charged: list[float | None] = []
    for row in saddle_rows:
        if row["hit"] == "1":
            saddle_charged.append(float(row["force_to_hit"]))
        else:
            saddle_charged.append(None)
    saddle_budget = int(saddle_rows[0]["budget"])
    return {
        "budget_differences": budget,
        "compared": True,
        "saddle_call_par2": call_par2(saddle_charged, saddle_budget),
        "saddle_hits": sum(row["hit"] == "1" for row in saddle_rows),
        "saddle_median_wall_seconds": median(
            [float(row["wall_seconds"]) for row in saddle_rows]
        ),
        "saddle_rows": len(saddle_rows),
        "scientific_mismatches": scientific,
    }


def _summary(rows: list[dict[str, str]], budget: int, reference: float) -> dict[str, object]:
    hits = sum(row["hit"] == "1" for row in rows)
    n = len(rows)
    low, high = wilson(hits, n)
    charged = [_charged(row) for row in rows]
    walls = [float(row["wall_seconds"]) for row in rows]
    hit_calls = [float(row["force_to_hit"]) for row in rows if row["hit"] == "1"]
    return {
        "budget": budget,
        "call_par2": call_par2(charged, budget),
        "hits": hits,
        "median_calls_on_hits": median(hit_calls) if hit_calls else None,
        "median_wall_seconds": median(walls),
        "n": n,
        "reference": reference,
        "tolerance": 0.001,
        "wilson_95": {"high": high, "low": low, "z": 1.959963984540054},
    }


def _write_archive(raw: Path, archive: Path) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    tar_path = archive.with_suffix("")
    if tar_path.suffix != ".tar":
        tar_path = archive.parent / (archive.name + ".tar")
    files = sorted(
        path for path in (raw / "seeds").rglob("*") if path.is_file()
    )
    with tarfile.open(tar_path, "w") as tar:
        for path in files:
            tar.add(path, arcname=path.relative_to(raw).as_posix())
    subprocess.run(
        ["zstd", "-q", "-f", "-T1", "-19", "-o", str(archive), str(tar_path)],
        check=True,
    )
    tar_path.unlink()


def _provenance(lines: list[tuple[str, object]]) -> str:
    return "".join(f"{key}={value}\n" for key, value in lines)


def seal(args: argparse.Namespace) -> None:
    raw = args.raw
    sealed = args.sealed
    paths = sorted((raw / "seeds").glob("*.csv"), key=lambda path: int(path.stem))
    expected = list(range(args.first, args.last + 1))
    found = [int(path.stem) for path in paths]
    if found != expected:
        raise SystemExit(f"{args.name} seeds {found[:3]}... != {expected[0]}..{expected[-1]}")
    rows = [_read_csv(path) for path in paths]
    hardware = machine_record(args.paper_cpu_model)
    if any(row["machine_class"] != hardware["machine_class"] for row in rows):
        raise SystemExit(f"{args.name} rows disagree on machine class")
    fields = ANNEAL_FIELDS if args.kind == "anneal" else GMIN_FIELDS
    key = "seed" if args.kind == "anneal" else "index"
    comparison = _compare(rows, args.saddle, key, fields)
    stats = _summary(rows, args.budget, args.reference)
    digests = sorted({row["config_digest"] for row in rows if "config_digest" in row})
    summary = {
        "anneal_commit": args.anneal_commit,
        "arm": args.arm,
        "budget": args.budget,
        "call_par2": stats["call_par2"],
        "config_digests": digests,
        "cpu_family": hardware["cpu_family"],
        "cpu_model": hardware["cpu_model"],
        "cpu_model_name": hardware["cpu_model_name"],
        "first": args.first,
        "hits": stats["hits"],
        "hypervisor": hardware["hypervisor"],
        "kind": args.kind,
        "last": args.last,
        "machine_class": hardware["machine_class"],
        "median_calls_on_hits": stats["median_calls_on_hits"],
        "median_wall_seconds": stats["median_wall_seconds"],
        "n_atoms": args.n_atoms,
        "n_seeds": stats["n"],
        "name": args.name,
        "paper_cpu_model": args.paper_cpu_model,
        "path": rows[0]["path"],
        "reference": args.reference,
        "saddle": comparison,
        "tolerance": 0.001,
        "wilson_95_high": stats["wilson_95"]["high"],
        "wilson_95_low": stats["wilson_95"]["low"],
    }
    sealed.mkdir(parents=True, exist_ok=True)
    for child in sealed.iterdir():
        if child.is_file():
            child.unlink()
    _write_archive(raw, args.archive)
    manifest_lines = []
    for path in sorted(path for path in (raw / "seeds").rglob("*") if path.is_file()):
        relative = path.relative_to(raw).as_posix()
        manifest_lines.append(f"{_sha256(path)}  {relative}\n")
    manifest_lines.append(f"{_sha256(args.archive)}  {args.archive.name}\n")
    manifest_lines.sort()
    provenance = _provenance(
        [
            ("anneal_base", "adfcec345f6f021f335df2ded3cb842c1edcfd4d"),
            ("anneal_commit", args.anneal_commit),
            ("archive", args.archive.name),
            ("arm", args.arm),
            ("budget", args.budget),
            ("bundle_csm_sha256", "8b90e31b25bf545de32469a733bec4e4eacf09145c621396a1af4cf88a0731f4"),
            ("bundle_packing_sha256", "576dc61168e59c6442c12f0f23c7a521f0de0352d965fdeac3afd123a85a4cf0"),
            ("chain_missing", "gmin-data/data150,gmin-data/data38csm,gmin-data/data38sym,gmin-data/data75,gmin-data/data98"),
            ("cpu_family", hardware["cpu_family"]),
            ("cpu_model", hardware["cpu_model"]),
            ("cpu_model_name", hardware["cpu_model_name"]),
            ("first", args.first),
            ("gfortran", args.gfortran),
            ("hit_rule", "best<=reference+0.001"),
            ("hypervisor", hardware["hypervisor"]),
            ("kind", args.kind),
            ("last", args.last),
            ("machine_class", hardware["machine_class"]),
            ("n_atoms", args.n_atoms),
            ("name", args.name),
            ("packing_bank", "70520413d6cae72bc8b7f9bcfcfbd7e6b8efe7ed"),
            ("path", rows[0]["path"]),
            ("reference", f"{args.reference:.6f}"),
            ("rustc", args.rustc),
            ("threads_per_process", 1),
            ("tolerance", "0.001"),
            ("wales_tarball_sha256", args.wales_sha256),
        ]
    )
    (sealed / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (sealed / "PROVENANCE").write_text(provenance, encoding="utf-8")
    (sealed / "MANIFEST.txt").write_text("".join(manifest_lines), encoding="utf-8")
    (sealed / "TERMINAL_OK").write_bytes(TERMINAL_PAYLOAD)
    records = []
    for name in ("MANIFEST.txt", "PROVENANCE", "TERMINAL_OK", "summary.json"):
        records.append(f"{_sha256(sealed / name)}  ./{name}\n")
    records.sort()
    (sealed / "SHA256SUMS").write_text("".join(records), encoding="utf-8")
    verify_sha256s(sealed)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--kind", choices=("anneal", "gmin"), required=True)
    parser.add_argument("--arm", default="")
    parser.add_argument("--n-atoms", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--reference", type=float, required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--sealed", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--saddle", type=Path)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--paper-cpu-model", type=int, default=173)
    parser.add_argument("--rustc", default="")
    parser.add_argument("--gfortran", default="")
    parser.add_argument("--wales-sha256", default="")
    seal(parser.parse_args())


if __name__ == "__main__":
    main()
