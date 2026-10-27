"""Write the audit verdict and seal every committed campaign file."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from workflow.jcc.artifact_integrity import verify_sha256s
from workflow.lj_csm.verdict import lj75_ready, load_summary, overall_ready
from workflow.scripts.vendor_pin import commit_from_gitrepo

TERMINAL_PAYLOAD = b"ok\n"
LJ75_NAMES = {"lj75-derived", "lj75-recommended"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sealed", type=Path, required=True)
    args = parser.parse_args()
    sealed = args.sealed
    summaries = [
        load_summary(path)
        for path in sorted(sealed.glob("*/summary.json"))
    ]
    anneal = [summary for summary in summaries if summary["kind"] == "anneal"]
    gmin = next(summary for summary in summaries if summary["name"] == "gmin-lj75")
    lj75 = [summary for summary in anneal if summary["name"] in LJ75_NAMES]
    lj75_status = "READY" if lj75_ready(lj75, gmin) else "NOT READY"
    overall_status = "READY" if overall_ready(anneal, gmin, LJ75_NAMES) else "NOT READY"
    boards = []
    for summary in summaries:
        saddle = summary["saddle"]
        boards.append(
            {
                "arm": summary["arm"],
                "call_par2": summary["call_par2"],
                "cpu_model": summary["cpu_model"],
                "hits": summary["hits"],
                "machine_class": summary["machine_class"],
                "median_wall_seconds": summary["median_wall_seconds"],
                "n_seeds": summary["n_seeds"],
                "name": summary["name"],
                "saddle_call_par2": saddle.get("saddle_call_par2"),
                "saddle_hits": saddle.get("saddle_hits"),
                "saddle_median_wall_seconds": saddle.get("saddle_median_wall_seconds"),
                "scientific_mismatches": len(saddle.get("scientific_mismatches", [])),
                "wilson_95_high": summary["wilson_95_high"],
                "wilson_95_low": summary["wilson_95_low"],
            }
        )
    verdict = {
        "boards": boards,
        "lj75": lj75_status,
        "overall": overall_status,
    }
    (sealed / "verdict.json").write_text(
        json.dumps(verdict, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    pin = commit_from_gitrepo(
        Path("anneal/.gitrepo").read_text(encoding="utf-8")
    )
    provenance = (
        f"anneal_commit={pin}\n"
        "anneal_pin_source=anneal/.gitrepo\n"
        "anneal_base=adfcec345f6f021f335df2ded3cb842c1edcfd4d\n"
        "packing_bank=70520413d6cae72bc8b7f9bcfcfbd7e6b8efe7ed\n"
        f"lj75={lj75_status}\n"
        f"overall={overall_status}\n"
    )
    (sealed / "PROVENANCE").write_text(provenance, encoding="utf-8")
    (sealed / "TERMINAL_OK").write_bytes(TERMINAL_PAYLOAD)
    for name in ("SHA256SUMS",):
        leftover = sealed / name
        if leftover.exists():
            leftover.unlink()
    records = []
    for path in sorted(sealed.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "SHA256SUMS" and path.parent == sealed:
            continue
        relative = "./" + path.relative_to(sealed).as_posix()
        records.append(f"{_sha256(path)}  {relative}\n")
    records.sort()
    (sealed / "SHA256SUMS").write_text("".join(records), encoding="utf-8")
    verify_sha256s(sealed)


if __name__ == "__main__":
    main()
