#!/usr/bin/env python3
"""Collect knockout and suite rows into tidy CSVs and SUMMARY.md (Python 3.9)."""
import csv
import glob
import os
import statistics
import sys

CAMP = os.path.expanduser("~/ljwork/jcim-knockouts")
RES = os.path.join(CAMP, "results")
RAW = os.path.join(RES, "raw")
SYSTEMS = ["lj38", "lj55", "lj75", "lj98", "lj104", "m80r6", "m80r14"]
SEEDS = list(range(2000, 2012))
COMMIT = open(os.path.join(CAMP, "SOURCE_COMMIT")).read().strip()


def read_knockout(system, arm, seed):
    path = os.path.join(RAW, "knockouts", f"{system}_{arm}_{seed}.out")
    if not os.path.exists(path):
        return None
    lines = open(path).read().splitlines()
    header = next((l for l in lines if l.startswith("system,code,seed")), None)
    row = next((l for l in lines if l.startswith(f"{system},anneal,")), None)
    if header is None or row is None:
        return None
    d = dict(zip(header.split(","), row.split(",")))
    hit = d["hit"] == "true"
    return {
        "system": system,
        "arm": arm,
        "seed": seed,
        "budget": int(d["budget"]),
        "hit": int(hit),
        "calls_to_hit": int(d["evals_to_hit"]) if hit else "",
        "calls_charged": int(d["charged"]),
        "best_energy": d["best"],
        "wall_s": d["wall_s"],
        "pot_s": d["pot_s"],
        "commit": COMMIT,
    }


def med(values):
    return statistics.median(values) if values else None


def fmt(x):
    if x is None:
        return "-"
    return f"{x:.1f}" if isinstance(x, float) and x != int(x) else f"{int(x)}"


def paired_table(rows, arm1, arm2, systems, key="system", seeds=None):
    """Markdown table of hits per arm and discordant seeds."""
    out = [
        f"| {key} | budget | n paired | {arm1} hits | {arm2} hits | only {arm1} | only {arm2} | "
        f"median calls-to-hit {arm1} | median calls-to-hit {arm2} | missing runs |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for s in systems:
        a = {r["seed"]: r for r in rows if r[key] == s and r["arm"] == arm1}
        b = {r["seed"]: r for r in rows if r[key] == s and r["arm"] == arm2}
        both = sorted(set(a) & set(b))
        expected = seeds if seeds is not None else sorted(set(a) | set(b))
        missing = 2 * len(expected) - len(a) - len(b)
        ha = sum(a[k]["hit"] for k in a)
        hb = sum(b[k]["hit"] for k in b)
        only_a = [k for k in both if a[k]["hit"] and not b[k]["hit"]]
        only_b = [k for k in both if b[k]["hit"] and not a[k]["hit"]]
        ca = med([a[k]["calls_to_hit"] for k in a if a[k]["hit"]])
        cb = med([b[k]["calls_to_hit"] for k in b if b[k]["hit"]])
        budget = next(iter(a.values()))["budget"] if a else (next(iter(b.values()))["budget"] if b else "-")
        la = f"{len(only_a)}" + (f" ({' '.join(map(str, only_a))})" if only_a else "")
        lb = f"{len(only_b)}" + (f" ({' '.join(map(str, only_b))})" if only_b else "")
        out.append(
            f"| {s} | {budget} | {len(both)} | {ha}/{len(a)} | {hb}/{len(b)} | {la} | {lb} | "
            f"{fmt(ca)} | {fmt(cb)} | {missing} |"
        )
    return "\n".join(out)


def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    md = ["# anneal knockouts and rescaling", "", f"Source commit: `{COMMIT}` (plus `nosym.patch`, env-gated).", ""]
    md.append("A hit is a quenched energy within 1e-3 of the Cambridge reference. Calls-to-hit medians are over the hitting runs only. "
              "Discordant counts are over seeds present in both arms; the seeds are listed in parentheses.")
    md.append("")
    kfields = ["system", "arm", "seed", "budget", "hit", "calls_to_hit", "calls_charged", "best_energy", "wall_s", "pot_s", "commit"]
    allrows = {}
    for arm in ("recommended", "move_choice", "nosym"):
        for s in SYSTEMS:
            for seed in SEEDS:
                r = read_knockout(s, arm, seed)
                if r is not None:
                    allrows[(s, arm, seed)] = r
    for name, arm2, title in (
        ("move_choice.csv", "move_choice", "A. Move-choice ablation (recommended vs H2H_KNOCKOUT=move_choice)"),
        ("symmetry.csv", "nosym", "B. Symmetry ablation (recommended vs H2H_NOSYM=1)"),
    ):
        rows = [allrows[k] for k in sorted(allrows, key=lambda k: (SYSTEMS.index(k[0]), k[1] != "recommended", k[2]))
                if k[1] in ("recommended", arm2)]
        write_csv(os.path.join(RES, name), rows, kfields)
        md += [f"## {title}", "", f"`{name}`: {len(rows)} rows of {2 * len(SYSTEMS) * len(SEEDS)} expected. "
               "The recommended rows are the same runs in both knockout files.", "",
               paired_table(rows, "recommended", arm2, SYSTEMS, seeds=SEEDS), ""]

    # Suite B
    bpath = os.path.join(RAW, "suites", "suite_b.csv")
    if os.path.exists(bpath):
        rows = list(csv.DictReader(open(bpath)))
        for r in rows:
            r["hit"] = int(r["hit"])
            r["seed"] = int(r["seed"])
            r["calls_to_hit"] = int(r["calls"]) if r["hit"] else ""
            r["commit"] = COMMIT
        fields = list(rows[0].keys())
        write_csv(os.path.join(RES, "suite_b.csv"), rows, fields)
        scales = []
        for r in rows:
            if r["scale_tag"] not in scales:
                scales.append(r["scale_tag"])
        arms = []
        for r in rows:
            if r["arm"] not in arms:
                arms.append(r["arm"])
        md += ["## C. Suite B: LJ38 under E' = alpha*E + gamma, 4e5 calls", "", f"`suite_b.csv`: {len(rows)} rows.", "",
               "| scale | alpha | gamma | arm | hits | median calls-to-hit | median calls (all runs) |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for sc in scales:
            for arm in arms:
                g = [r for r in rows if r["scale_tag"] == sc and r["arm"] == arm]
                if not g:
                    continue
                h = sum(r["hit"] for r in g)
                md.append(f"| {sc} | {g[0]['alpha']} | {g[0]['gamma']} | {arm} | {h}/{len(g)} | "
                          f"{fmt(med([r['calls_to_hit'] for r in g if r['hit']]))} | {fmt(med([int(r['calls']) for r in g]))} |")
        md.append("")
        md += ["Paired against scale_1 within each arm (same seeds):", "",
               "| arm | scale | hits scale_1 | hits scale | only scale_1 | only scale | runs with calls identical to scale_1 |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for arm in arms:
            base = {r["seed"]: r for r in rows if r["scale_tag"] == "scale_1" and r["arm"] == arm}
            for sc in scales:
                if sc == "scale_1":
                    continue
                o = {r["seed"]: r for r in rows if r["scale_tag"] == sc and r["arm"] == arm}
                both = sorted(set(base) & set(o))
                oa = [k for k in both if base[k]["hit"] and not o[k]["hit"]]
                ob = [k for k in both if o[k]["hit"] and not base[k]["hit"]]
                same = sum(1 for k in both if base[k]["calls"] == o[k]["calls"])
                md.append(f"| {arm} | {sc} | {sum(base[k]['hit'] for k in base)}/{len(base)} | {sum(o[k]['hit'] for k in o)}/{len(o)} | "
                          f"{len(oa)}{' (' + ' '.join(map(str, oa)) + ')' if oa else ''} | {len(ob)}{' (' + ' '.join(map(str, ob)) + ')' if ob else ''} | {same}/{len(both)} |")
        md.append("")
        md += ["Paired between arms within each scale:", ""]
        for a1, a2 in (("info_rl", "recommended"), ("info_rl", "info_rl_fixed_t"), ("info_rl_fixed_t", "recommended")):
            for r in rows:
                r["budget"] = r["budget"]
            md += [paired_table(rows, a1, a2, scales, key="scale_tag"), ""]
    else:
        md += ["## C. Suite B", "", "No suite_b.csv was produced.", ""]

    # Suite A
    arows = []
    for p in sorted(glob.glob(os.path.join(RAW, "suites", "suite_a_*.csv"))):
        arows += list(csv.DictReader(open(p)))
    if arows:
        for r in arows:
            r["hit"] = int(r["hit"])
            r["seed"] = int(r["seed"])
            r["calls_to_hit"] = int(r["calls"]) if r["hit"] else ""
            r["commit"] = COMMIT
        write_csv(os.path.join(RES, "suite_a.csv"), arows, list(arows[0].keys()))
        md += ["## C. Suite A: info_rl ablation arms", "", f"`suite_a.csv`: {len(arows)} rows.", "",
               "| system | budget | arm | hits | median calls-to-hit | only info_rl hits (vs this arm) | only this arm hits |", "| --- | --- | --- | --- | --- | --- | --- |"]
        systems = []
        for r in arows:
            if r["system"] not in systems:
                systems.append(r["system"])
        for s in systems:
            arms = []
            for r in arows:
                if r["system"] == s and r["arm"] not in arms:
                    arms.append(r["arm"])
            base = {r["seed"]: r for r in arows if r["system"] == s and r["arm"] == "info_rl"}
            for arm in arms:
                g = {r["seed"]: r for r in arows if r["system"] == s and r["arm"] == arm}
                h = sum(r["hit"] for r in g.values())
                both = sorted(set(base) & set(g))
                oa = [k for k in both if base[k]["hit"] and not g[k]["hit"]]
                ob = [k for k in both if g[k]["hit"] and not base[k]["hit"]]
                d1 = "-" if arm == "info_rl" else f"{len(oa)}{' (' + ' '.join(map(str, oa)) + ')' if oa else ''}"
                d2 = "-" if arm == "info_rl" else f"{len(ob)}{' (' + ' '.join(map(str, ob)) + ')' if ob else ''}"
                md.append(f"| {s} | {next(iter(g.values()))['budget']} | {arm} | {h}/{len(g)} | "
                          f"{fmt(med([r['calls_to_hit'] for r in g.values() if r['hit']]))} | {d1} | {d2} |")
        md.append("")
    else:
        md += ["## C. Suite A", "", "No suite_a rows were produced.", ""]
    open(os.path.join(RES, "SUMMARY.md"), "w").write("\n".join(md) + "\n")
    sys.stdout.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
