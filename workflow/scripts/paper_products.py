"""Tables and figures that read sealed or committed products only."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

from workflow.scripts.config_stack import load_stack
from workflow.scripts.seal_job import job_fields, seal


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _even_median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise SystemExit("median of an empty sample")
    if count % 2 == 1:
        return ordered[count // 2]
    return (ordered[count // 2 - 1] + ordered[count // 2]) / Decimal(2)


def _seal_dir(small_dir: Path, status: dict, args, system: str, method: str, budget: int) -> None:
    _write(small_dir / "status.json", status)
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=Path(args.configfile[-1]),
        seed=0,
        budget=budget,
        system=system,
        method=method,
        mechanism="paper",
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(small_dir, None, None, fields)


def _config(args) -> dict:
    return load_stack([Path(path) for path in args.configfile])


def command_gofee(args) -> int:
    rows = list(csv.DictReader(args.competitors.open(encoding="utf-8")))
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        grouped.setdefault((row["system"], row["code"]), []).append(row)
    competitors = []
    for system in sorted({row["system"] for row in rows}):
        codes = []
        for (row_system, code), group in grouped.items():
            if row_system != system:
                continue
            energies = [Decimal(item["energy"]) for item in group if item["energy"]]
            walls = [Decimal(item["wall_s"]) for item in group if item["wall_s"]]
            codes.append(
                {
                    "code": code,
                    "median_energy": str(_even_median(energies)),
                    "median_wall_s": str(_even_median(walls)),
                    "n": len(group),
                    "successes": sum(item["success"] == "1" for item in group),
                }
            )
        if not codes:
            continue
        competitors.extend(
            {
                "code": item["code"],
                "median_energy": str(item["median_energy"]),
                "median_wall_s": str(item["median_wall_s"]),
                "n": item["n"],
                "successes": item["successes"],
                "system": system,
            }
            for item in codes
        )
    status = {
        "anneal_budget": int(args.budget),
        "best_energy": None,
        "competitors": competitors,
        "cost_breakdown": "absent",
        "gofee_rows": "absent",
        "launched": False,
        "measurement": False,
        "cpu_model_id": "207",
        "provenance": "verified-from-handoff",
        "single_cpu_model": True,
        "status": "incomplete",
        "wall_cap": {},
        "wall_cap_formed": False,
        "wall_cap_meaning": "no wall cap; partial medians are not the equal-wall cap",
    }
    args.small_dir.mkdir(parents=True, exist_ok=True)
    (args.small_dir / "competitors.json").write_text(
        json.dumps(competitors, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _seal_dir(args.small_dir, status, args, "gofee", "summary", int(args.budget))
    return 0


def command_entropy(args) -> int:
    records = json.loads(args.summary.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        print("entropy summary is empty", file=sys.stderr)
        return 2
    per_seed = "absent"
    if args.per_seed_status is not None:
        per_seed_payload = json.loads(args.per_seed_status.read_text(encoding="utf-8"))
        if per_seed_payload.get("status") == "reproduced" and per_seed_payload.get(
            "measurement"
        ):
            per_seed = "reproduced"
        else:
            per_seed = str(per_seed_payload.get("status", "absent"))
    args.small_dir.mkdir(parents=True, exist_ok=True)
    (args.small_dir / "summary.json").write_text(
        json.dumps(records, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    status = {
        "best_energy": None,
        "launched": False,
        "measurement": True,
        "n_rows": len(records),
        "per_seed_csv": per_seed,
        "status": "committed_aggregate",
    }
    _seal_dir(args.small_dir, status, args, "entropy", "summary", 0)
    return 0


def _active_count(config: dict, count: int) -> int:
    if config.get("campaign_smoke"):
        return 1
    return int(count)


def command_family(args) -> int:
    config = _config(args)
    rows = []

    def add(family, system, method, reference, expected, budget, status="not_run"):
        rows.append(
            {
                "best_energy": None,
                "budget": budget,
                "dag_seeds": _active_count(config, expected),
                "expected_seeds": expected,
                "family": family,
                "method": method,
                "reference": reference,
                "status": status,
            }
        )

    for system, block in config["lj"]["systems"].items():
        for preset in config["lj"]["presets"]:
            add("lj", system, preset, block["energy"], block["seed_count"], block["budget"])
    for rho, sizes in config["morse"]["energies"].items():
        for size, energy in sizes.items():
            add(
                "morse",
                f"n{size}",
                f"rho-{rho}",
                energy,
                config["morse"]["seed_count"],
                config["morse"]["budget"],
            )
    for system, block in config["metals"]["systems"].items():
        add(
            "metals",
            system,
            block["potential_name"],
            block["energy"],
            config["metals"]["seed_count"],
            config["metals"]["budget"],
        )
    for cell in config["surfaces"]["cells"]:
        add(
            "surfaces",
            cell["slab"],
            cell["adsorbate"],
            config["surfaces"]["cuh2_energy"] if cell["slab"].startswith("cuh2") else None,
            config["surfaces"]["seed_count"],
            config["surfaces"]["budget"],
        )
    for system, block in config["molecular"]["systems"].items():
        add("molecular", system, "anneal", block["energy"], config["molecular"]["ensemble_count"], config["molecular"]["budget"])
        add("molecular", system, "crest", block["energy"], config["molecular"]["ensemble_count"], config["molecular"]["budget"])
    for system in config["gofee"]["systems"]:
        add("gofee", system, "gofee", config["lj"]["systems"][system]["energy"], config["gofee"]["seed_count"], config["gofee"]["budget"], "absent")
    for system, block in config["entropy"]["systems"].items():
        for preset in config["entropy"]["presets"]:
            for arm in config["entropy"]["arms"]:
                add("entropy", system, f"{preset}/{arm}", block["energy"], block["seed_count"], block["budget"])
    for mechanism in config["ablations"]["mechanisms"]:
        for arm in config["ablations"]["arms"]:
            for system in config["ablations"]["systems"]:
                add("ablation", system, f"{mechanism}/{arm}", config["lj"]["systems"][system]["energy"], config["ablations"]["index_count"], config["ablations"]["budget"])
    for method in config["competitors"]["methods"]:
        for system in config["competitors"]["systems"]:
            add("competitors", system, method["name"], config["lj"]["systems"][system]["energy"], config["competitors"]["seed_count"], config["competitors"]["budget"], "absent")
    for system in config["ensemble"]["systems"]:
        for arm in config["ensemble"]["arms"]:
            add("ensemble", system, arm, config["lj"]["systems"][system]["energy"], config["ensemble"]["index_count"], config["ensemble"]["budget"])
    for system in config["occupancy"]["systems"]:
        budget = config["occupancy"]["budgets"][system]
        state = "absent" if int(budget) <= 0 else "not_run"
        add("occupancy", system, "shared", config["lj"]["systems"][system]["energy"], config["occupancy"]["index_count"], budget, state)
    args.small_dir.mkdir(parents=True, exist_ok=True)
    (args.small_dir / "families.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _seal_dir(
        args.small_dir,
        {
            "best_energy": None,
            "launched": False,
            "measurement": False,
            "n_rows": len(rows),
            "status": "not_run",
        },
        args,
        "families",
        "status",
        0,
    )
    return 0


def _read_status(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _csv(path: Path, rows: list[dict]) -> None:
    fieldnames = list(rows[0]) if rows else ["status"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _tex(path: Path, caption: str, rows: list[dict]) -> None:
    columns = list(rows[0]) if rows else ["status"]
    lines = [
        "% generated from sealed status files",
        "\\begin{table}",
        "\\centering",
        "\\caption{" + caption + "}",
        "\\begin{tabular}{" + ("l" * len(columns)) + "}",
        " & ".join(column.replace("_", "\\_") for column in columns) + " \\\\",
        "\\hline",
    ]
    for row in rows:
        cells = [str(row[column]).replace("_", "\\_") for column in columns]
        lines.append(" & ".join(cells) + " \\\\")
    lines.extend(["\\end{tabular}", "\\end{table}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def _svg_text(path: Path, title: str, lines: list[str]) -> None:
    height = 40 + 22 * len(lines)
    body = [f'<text x="20" y="{36 + 22 * index}" font-size="14">{line}</text>' for index, line in enumerate(lines)]
    path.write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{height}">',
                f'<text x="20" y="24" font-size="16">{title}</text>',
                *body,
                "</svg>",
                "",
            ]
        ),
        encoding="utf-8",
    )


def command_tables(args) -> int:
    family = _read_status(args.family_status)
    gofee = _read_status(args.gofee_status)
    entropy = _read_status(args.entropy_status)
    water = _read_status(args.water_status)
    if water.get("status") not in {"reproduced", "verified-from-handoff"} or not water.get("measurement"):
        print("water table requires a sealed handoff measurement", file=sys.stderr)
        return 2
    water_label = (
        "verified-from-handoff"
        if water.get("status") == "reproduced" and not water.get("launched")
        else water.get("status")
    )
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    families = json.loads(args.families_json.read_text(encoding="utf-8"))
    _csv(out / "families.csv", families)
    _tex(out / "families.tex", "Search families. Blank energies are not runs.", families)
    water_rows = [
        {
            "quantity": "paired_median_s",
            "value": water["median_s"],
        },
        {
            "quantity": "status",
            "value": water_label,
        },
    ]
    _csv(out / "water.csv", water_rows)
    _tex(out / "water.tex", "Water hexamer paired median from the sealed bootstrap.", water_rows)
    gofee_rows = []
    for item in gofee["competitors"]:
        gofee_rows.append(
            {
                "median_energy": item["median_energy"],
                "median_wall_s": item["median_wall_s"],
                "n": item["n"],
                "status": "verified-from-handoff",
                "system": item["system"],
                "method": item["code"],
            }
        )
    for system in ("lj38", "lj75"):
        gofee_rows.append(
            {
                "median_energy": "",
                "median_wall_s": "",
                "n": 0,
                "status": "absent",
                "system": system,
                "method": "gofee",
            }
        )
    _csv(out / "gofee.csv", gofee_rows)
    _tex(out / "gofee.tex", "Equal-wall competitors. GOFEE rows are absent.", gofee_rows)
    entropy_records = json.loads(args.entropy_summary.read_text(encoding="utf-8"))
    entropy_rows = [
        {
            "arm": item["arm"],
            "hits": item["hits"],
            "n": item["n"],
            "n_seeds": item["n_seeds"],
            "par2": item["par2"],
            "preset": item["preset"],
            "reference": item["reference"],
        }
        for item in entropy_records
    ]
    _csv(out / "entropy.csv", entropy_rows)
    _tex(out / "entropy.tex", "Entropy-temperature aggregate from the committed summary.", entropy_rows)
    _svg_text(
        out / "water_gap.svg",
        "Water v7 paired median (anneal minus CREST)",
        [f"median {water['median_s']} s", f"status {water_label}", "launched false"],
    )
    entropy_lines = [
        f"LJ{item['n']} {item['preset']} {item['arm']} par2 {item['par2']}"
        for item in entropy_records
    ]
    _svg_text(out / "entropy_par2.svg", "Entropy-temperature PAR2", entropy_lines)
    board = json.loads(args.lj_board.read_text(encoding="utf-8"))
    lj_rows = board.get("rows") or [
        {
            "calls": "",
            "energy": "",
            "hit": "",
            "preset": "",
            "seed": "",
            "status": board.get("status", "absent"),
            "system": "",
        }
    ]
    _csv(out / "lj.csv", lj_rows)
    _tex(out / "lj.tex", "LJ cells produced by lj_cell.", lj_rows)
    input_rows = []
    for label, path in (
        ("entropy_t_per_seed", args.entropy_input_status),
        ("reference_minima", args.reference_input_status),
        ("lj150_budget", args.lj150_input_status),
        ("gofee_equal_wall_cost_shares", args.gofee_input_status),
        ("lj_occupancy_calibration", args.calibration_status),
    ):
        payload = json.loads(path.read_text(encoding="utf-8"))
        input_rows.append(
            {
                "rule": label,
                "status": payload.get("status", "absent"),
                "measurement": payload.get("measurement"),
                "launched": payload.get("launched"),
            }
        )
    _csv(out / "inputs.csv", input_rows)
    _tex(out / "inputs.tex", "Recorded inputs and fail-closed remainders.", input_rows)
    trace_rows = []
    for path in args.lj_trace_status:
        payload = json.loads(path.read_text(encoding="utf-8"))
        trace_rows.append(
            {
                "best": payload.get("best", ""),
                "calls_to_hit": payload.get("calls_to_hit", ""),
                "events": payload.get("events", ""),
                "preset": payload.get("preset", ""),
                "seed": payload.get("seed", ""),
                "status": payload.get("status", "absent"),
                "trace_matches_quiet": payload.get("trace_matches_quiet", ""),
            }
        )
    if not trace_rows:
        trace_rows.append(
            {
                "best": "",
                "calls_to_hit": "",
                "events": "",
                "preset": "",
                "seed": "",
                "status": "absent",
                "trace_matches_quiet": "",
            }
        )
    _csv(out / "lj_trace.csv", trace_rows)
    _tex(out / "lj_trace.tex", "Traced LJ38 seed. Quiet and traced runs share the hit.", trace_rows)
    if args.entropy_diagnostic and args.entropy_diagnostic.is_file():
        diagnostic = json.loads(args.entropy_diagnostic.read_text(encoding="utf-8"))
        entropy_t_rows = diagnostic.get("rows") or []
        entropy_t_status = diagnostic.get("status", "absent")
    else:
        entropy_t_rows = []
        entropy_t_status = "absent"
    if not entropy_t_rows:
        entropy_t_rows = [
            {
                "arm": "",
                "bug_fields": "",
                "hits": "",
                "n": "",
                "n_seeds": "",
                "par2": "",
                "preset": "",
                "status": entropy_t_status,
                "system": "",
            }
        ]
    else:
        for row in entropy_t_rows:
            row["status"] = entropy_t_status
    _csv(out / "entropy_t.csv", entropy_t_rows)
    _tex(
        out / "entropy_t.tex",
        "Entropy-temperature grid produced by entropy_t.",
        entropy_t_rows,
    )
    entropy_t_lines = [
        f"LJ{row.get('n', '')} {row.get('preset', '')} {row.get('arm', '')} par2 {row.get('par2', '')}"
        for row in entropy_t_rows
        if row.get("par2")
    ] or [f"status {entropy_t_status}"]
    _svg_text(out / "entropy_t_par2.svg", "Entropy-temperature PAR2 from entropy_t", entropy_t_lines)
    manifest_lines = []
    for path in sorted(out.iterdir(), key=lambda item: item.name):
        if path.name in {"SHA256SUMS", "MANIFEST.txt", "TERMINAL_OK", "hw.json", "archive.sha256", "status.json"}:
            continue
        if path.is_file():
            manifest_lines.append(path.name)
    (out / "MANIFEST.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    status = {
        "best_energy": None,
        "entropy_status": entropy["status"],
        "family_rows": family["n_rows"],
        "gofee_status": gofee["status"],
        "launched": False,
        "measurement": True,
        "status": "sealed",
        "lj_status": board.get("status", "absent"),
        "lj_trace_status": trace_rows[0].get("status", "absent"),
        "entropy_t_status": entropy_t_status,
        "water_median_s": water["median_s"],
        "water_status": water_label,
    }
    _seal_dir(out, status, args, "paper", "tables", 0)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--configfile", action="append", required=True)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    sub = parser.add_subparsers(dest="command", required=True)

    gofee = sub.add_parser("gofee")
    gofee.add_argument("--competitors", type=Path, required=True)
    gofee.add_argument("--small-dir", type=Path, required=True)
    gofee.add_argument("--budget", type=int, required=True)

    entropy = sub.add_parser("entropy")
    entropy.add_argument("--summary", type=Path, required=True)
    entropy.add_argument("--small-dir", type=Path, required=True)
    entropy.add_argument("--per-seed-status", type=Path)

    family = sub.add_parser("family")
    family.add_argument("--small-dir", type=Path, required=True)

    tables = sub.add_parser("tables")
    tables.add_argument("--family-status", type=Path, required=True)
    tables.add_argument("--families-json", type=Path, required=True)
    tables.add_argument("--gofee-status", type=Path, required=True)
    tables.add_argument("--entropy-status", type=Path, required=True)
    tables.add_argument("--entropy-summary", type=Path, required=True)
    tables.add_argument("--water-status", type=Path, required=True)
    tables.add_argument("--lj-board", type=Path, required=True)
    tables.add_argument("--entropy-input-status", type=Path, required=True)
    tables.add_argument("--reference-input-status", type=Path, required=True)
    tables.add_argument("--lj150-input-status", type=Path, required=True)
    tables.add_argument("--gofee-input-status", type=Path, required=True)
    tables.add_argument("--calibration-status", type=Path, required=True)
    tables.add_argument("--lj-trace-status", type=Path, action="append", default=[])
    tables.add_argument("--entropy-diagnostic", type=Path)
    tables.add_argument("--out-dir", type=Path, required=True)

    args = parser.parse_args()
    if args.command == "gofee":
        return command_gofee(args)
    if args.command == "entropy":
        return command_entropy(args)
    if args.command == "family":
        return command_family(args)
    if args.command == "tables":
        return command_tables(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
