"""Score one anneal arm or one CREST window.

A named isomer is inside the IRA gate. Anneal's hit is that predicate on the final geometry. CREST's inside_gate is that predicate on at least one frame.

Anneal rows keep the v7 columns and append the prism gap the driver prints.
CREST counts every gofee_geometry line, including a line with no RMSD.
"""

import csv
import hashlib
import re
import sys
from pathlib import Path


ANNEAL_FIELDS = [
    "seed",
    "hit",
    "isomer",
    "rmsd_A",
    "reason",
    "wall_s",
    "force_calls",
    "first_hit_calls",
    "first_hit_wall_s",
    "first_hit_isomer",
    "first_prism_calls",
    "first_prism_wall_s",
    "saturated",
    "best_energy_eV",
    "tblite_refused",
    "tblite_cold_retries",
    "tblite_singlepoints",
    "intact_start",
    "intact_end",
    "spread",
    "visits",
    "trace_calls",
    "unseen_mass",
    "singletons",
    "doubletons",
    "hatch",
    "esty_upper",
    "cpu",
    "prism_rmsd_A",
    "prism_delta_eV",
    "answer_gradient",
    "external_polish",
    "external_polish_calls",
    "external_polish_wall_s",
    "start_xyz",
    "phase_engine_load_s",
    "phase_reference_eval_s",
    "phase_before_wall_s",
    "phase_after_wall_s",
    "phase_matched_wall_s",
]

CREST_FIELDS = [
    "run",
    "exit",
    "wall_s",
    "engrad_cap_calls",
    "optimized",
    "of",
    "frames_scored",
    "ira_match_failed",
    "assigned",
    "prism_frames",
    "best_rmsd_A",
    "best_isomer",
    "best_frame",
    "inside_gate",
    "inside_isomers",
    "trj_sha256",
    "cpu",
    "post_cap_s",
]


def kv(text):
    found = {}
    for line in text.splitlines():
        if ": " not in line:
            continue
        key, value = line.split(": ", 1)
        found[key] = value
    return found


def last_int(text, key):
    matches = re.findall(rf"^{key}: (\d+)\s*$", text, flags=re.M)
    return matches[-1] if matches else ""


def last_trace(text):
    rows = []
    for line in text.splitlines():
        if not line.startswith("good_turing_trace:"):
            continue
        fields = {}
        for part in line.split()[1:]:
            if "=" in part:
                name, value = part.split("=", 1)
                fields[name] = value
        rows.append(fields)
    return rows[-1] if rows else {}


def cpu_of(path):
    if path.is_file():
        return path.read_text().strip()
    return ""


def score_anneal(root, dest):
    root = Path(root)
    rows = []
    for path in sorted(root.glob("seed-*.txt"), key=lambda item: int(item.stem.split("-")[1])):
        seed = path.stem.split("-")[1]
        fields = kv(path.read_text())
        err_path = root / "logs" / f"seed-{seed}.err"
        err = err_path.read_text() if err_path.is_file() else ""
        trace = last_trace(fields and path.read_text() or "")
        rows.append(
            {
                "seed": seed,
                "hit": fields.get("hit", ""),
                "isomer": fields.get("isomer", ""),
                "rmsd_A": fields.get("isomer_rmsd_A", ""),
                "reason": fields.get("isomer_reason", ""),
                "wall_s": fields.get("wall_seconds", ""),
                "force_calls": fields.get("force_calls", ""),
                "first_hit_calls": fields.get("first_hit_calls", ""),
                "first_hit_wall_s": fields.get("first_hit_wall_seconds", ""),
                "first_hit_isomer": fields.get("first_hit_isomer", ""),
                "first_prism_calls": fields.get("first_prism_calls", ""),
                "first_prism_wall_s": fields.get("first_prism_wall_seconds", ""),
                "saturated": fields.get("good_turing_saturated", ""),
                "best_energy_eV": fields.get("best_energy", ""),
                "tblite_refused": last_int(err, "tblite_refused"),
                "tblite_cold_retries": last_int(err, "tblite_cold_retries"),
                "tblite_singlepoints": last_int(err, "tblite_singlepoints"),
                "intact_start": fields.get("start_monomers_intact", ""),
                "intact_end": fields.get("best_monomers_intact", ""),
                "spread": fields.get("start_spread_steps", ""),
                "visits": trace.get("visits", ""),
                "trace_calls": trace.get("force_calls", ""),
                "unseen_mass": trace.get("unseen_mass", ""),
                "singletons": trace.get("singletons", ""),
                "doubletons": trace.get("doubletons", ""),
                "hatch": trace.get("hatch", ""),
                "esty_upper": trace.get("esty_upper", ""),
                "cpu": cpu_of(root / "logs" / f"seed-{seed}.cpu"),
                "prism_rmsd_A": fields.get("prism_rmsd_A", ""),
                "prism_delta_eV": fields.get("prism_delta_eV", ""),
                "answer_gradient": fields.get("answer_gradient", ""),
                "external_polish": fields.get("external_polish", ""),
                "external_polish_calls": fields.get("external_polish_calls", ""),
                "external_polish_wall_s": fields.get("external_polish_wall_seconds", ""),
                "start_xyz": fields.get("start_xyz", ""),
                "phase_engine_load_s": fields.get("phase_engine_load_seconds", ""),
                "phase_reference_eval_s": fields.get("phase_reference_eval_seconds", ""),
                "phase_before_wall_s": fields.get("phase_before_wall_seconds", ""),
                "phase_after_wall_s": fields.get("phase_after_wall_seconds", ""),
                "phase_matched_wall_s": fields.get("phase_matched_wall_seconds", ""),
            }
        )
    write_csv(dest, ANNEAL_FIELDS, rows)


def score_crest(root, dest):
    root = Path(root)
    rows = []
    runs = sorted(root.glob("run-*"), key=lambda item: int(item.name.split("-")[1]))
    for run in runs:
        number = run.name.split("-")[1]
        wall_text = (run / "wall.txt").read_text() if (run / "wall.txt").is_file() else ""
        wall = ""
        match = re.search(r"WALL\s+([0-9.]+)", wall_text)
        if match:
            wall = match.group(1)
        score = (run / "score.txt").read_text() if (run / "score.txt").is_file() else ""
        geometries = []
        for line in score.splitlines():
            if not line.startswith("gofee_geometry:"):
                continue
            geometries.append(line)
        failed = sum("species-aware IRA match failed" in line for line in geometries)
        named = []
        best = None
        prism = 0
        for line in geometries:
            isomer = field(line, "isomer")
            rmsd = field(line, "isomer_rmsd_A")
            frame = Path(line.split()[1]).name
            if isomer == "prism":
                prism += 1
            if isomer and isomer != "unassigned":
                named.append(isomer)
            if rmsd in ("", "none"):
                continue
            value = float(rmsd)
            if best is None or value < best[0]:
                best = (value, isomer, frame)
        log = (run / "crest.log").read_text(errors="replace") if (run / "crest.log").is_file() else ""
        post_cap = post_cap_seconds(log)
        optimized = ""
        of = ""
        found = re.search(r"(\d+) of (\d+) structures successfully optimized", log)
        if found:
            optimized, of = found.group(1), found.group(2)
        cap = (run / "engrad_cap.txt").read_text().strip() if (run / "engrad_cap.txt").is_file() else ""
        trj = run / "crest_dynamics.trj"
        digest = hashlib.sha256(trj.read_bytes()).hexdigest() if trj.is_file() else ""
        exit_code = (run / "exit.txt").read_text().strip() if (run / "exit.txt").is_file() else ""
        inside = sorted(set(named))
        rows.append(
            {
                "run": number,
                "exit": exit_code,
                "wall_s": wall,
                "engrad_cap_calls": cap,
                "optimized": optimized,
                "of": of,
                "frames_scored": str(len(geometries)),
                "ira_match_failed": str(failed),
                "assigned": str(len(named)),
                "prism_frames": str(prism),
                "best_rmsd_A": "" if best is None else f"{best[0]:.6f}",
                "best_isomer": "" if best is None else best[1],
                "best_frame": "" if best is None else best[2],
                "inside_gate": "1" if named else "0",
                "inside_isomers": " ".join(inside),
                "trj_sha256": digest,
                "cpu": cpu_of(run / "cpu"),
                "post_cap_s": "" if post_cap is None else f"{post_cap:.6f}",
            }
        )
    write_csv(dest, CREST_FIELDS, rows)


def post_cap_seconds(log):
    """Wall time of the multilevel ensemble after the energy+gradient cap.

    CREST prints this after ``Total runtime for N optimizations``. It is
    inside ``wall.txt`` and has no anneal counterpart.
    """
    match = re.search(
        r"Total runtime for \d+ optimizations:\s*\n"
        r"\s*\* wall-time:\s*(\d+) d,\s*(\d+) h,\s*(\d+) min,\s*([0-9.]+) sec",
        log,
    )
    if match is None:
        return None
    days, hours, minutes, seconds = match.groups()
    return (
        int(days) * 86400
        + int(hours) * 3600
        + int(minutes) * 60
        + float(seconds)
    )


def field(line, name):
    match = re.search(rf"{name}: (\S+)", line)
    return match.group(1) if match else ""


def write_csv(dest, fields, rows):
    with open(dest, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    kind, root, dest = sys.argv[1], sys.argv[2], sys.argv[3]
    if kind == "anneal":
        score_anneal(root, dest)
    elif kind == "crest":
        score_crest(root, dest)
    else:
        raise SystemExit(f"unknown kind {kind}")


if __name__ == "__main__":
    main()
