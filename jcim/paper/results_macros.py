#!/usr/bin/env python3
"""Write results_macros.tex and the result tables from the campaign rows.

    results_macros.py --eval ROWS.csv [ROWS.csv ...] [--choices CHOICES.csv ...]
                      [--paired NAME=FILE.csv ...] [--pins KEY=VALUE ...] --out DIR

Evaluation rows are the ones scripts/gmin_panel/tuned.py writes: one row per
(system, code, seed) with hit, calls, calls_to_hit and best.  A paired file
holds two arms of this code on the same seeds: system, arm, seed, budget, hit,
calls, calls_to_hit, best.  Every number the manuscript prints is a key in
results_macros.tex; the manuscript never holds a typed result.
"""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

ATOMIC = ["lj38", "lj75", "lj98", "lj104", "m80r6", "m80r14", "au38"]
NAMES = {
    "lj38": r"LJ\(_{38}\)", "lj55": r"LJ\(_{55}\)", "lj75": r"LJ\(_{75}\)",
    "lj98": r"LJ\(_{98}\)", "lj104": r"LJ\(_{104}\)",
    "m80r6": r"M\(_{80}\), \(\rho=6\)", "m80r14": r"M\(_{80}\), \(\rho=14\)",
    "au38": r"Au\(_{38}\)",
}


def name(system: str) -> str:
    if system in NAMES:
        return NAMES[system]
    if system.startswith("tip4p"):
        return rf"(H\(_2\)O)\(_{{{system[5:].lstrip('_n')}}}\)"
    return system.replace("_", r"\_")


def type7(values: list[float], q: float) -> float:
    xs = sorted(values)
    if not xs:
        return math.nan
    h = (len(xs) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (h - lo) * (xs[hi] - xs[lo])


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fisher(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for the table [[a, b], [c, d]]."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d

    def pmf(x: int) -> float:
        return math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)

    p0 = pmf(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(pmf(x) for x in range(lo, hi + 1) if pmf(x) <= p0 * (1 + 1e-9)))


def mann_whitney(x: list[float], y: list[float]) -> float:
    """Two-sided p, normal approximation with tie and continuity corrections."""
    pooled = sorted([(v, 0) for v in x] + [(v, 1) for v in y])
    n1, n2 = len(x), len(y)
    if n1 == 0 or n2 == 0:
        return math.nan
    ranks = [0.0] * len(pooled)
    ties = 0.0
    i = 0
    while i < len(pooled):
        j = i
        while j + 1 < len(pooled) and pooled[j + 1][0] == pooled[i][0]:
            j += 1
        for k in range(i, j + 1):
            ranks[k] = (i + j) / 2 + 1
        t = j - i + 1
        ties += t**3 - t
        i = j + 1
    r1 = sum(r for r, (_, g) in zip(ranks, pooled) if g == 0)
    u = r1 - n1 * (n1 + 1) / 2
    n = n1 + n2
    var = n1 * n2 / 12 * ((n + 1) - ties / (n * (n - 1)))
    if var <= 0:
        return 1.0
    z = (abs(u - n1 * n2 / 2) - 0.5) / math.sqrt(var)
    return min(1.0, math.erfc(max(z, 0.0) / math.sqrt(2)))


def mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2**n
    return min(1.0, 2 * tail)


def fmt_p(p: float) -> str:
    if math.isnan(p):
        return "--"
    if p >= 0.995:
        return "1"
    if p >= 0.01:
        return f"{p:.2f}"
    m, e = f"{p:.1e}".split("e")
    return rf"\({m}\times 10^{{{int(e)}}}\)"


def fmt_calls(v: float) -> str:
    if math.isnan(v):
        return "--"
    return f"{v:,.0f}".replace(",", r"\,")


def fmt_budget(b: float) -> str:
    e = math.floor(math.log10(b))
    return rf"\({b / 10**e:g}\times 10^{{{e}}}\)"


def read(paths: list[Path]) -> list[dict]:
    rows: list[dict] = []
    for p in paths:
        with open(p, newline="") as fh:
            rows.extend(csv.DictReader(fh))
    return rows


def cost(row: dict) -> float:
    """Calls to the hit; a miss ranks above every hit."""
    if int(row["hit"]):
        return float(row.get("calls_to_hit") or row["calls"])
    return float(row["budget"]) + 1.0


def summarise_eval(rows: list[dict]) -> dict:
    cells: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        cells[r["system"]][r["code"]].append(r)
    return cells


def tuned_table(cells: dict, systems: list[str], label: str, caption: str,
                macros: dict) -> str:
    """anneal against GMIN at its tuned and at its default settings.

    The tests compare anneal with the better GMIN arm of the cluster: more
    hits, and at equal hits the lower median.
    """
    present = [s for s in systems if s in cells]
    m = max(len(present), 1)
    lines = [
        r"\begin{table}", rf"\caption{{{caption}}}", rf"\label{{{label}}}", r"\centering", r"\footnotesize",
        r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lrrrrrrrrr@{}}", r"\toprule",
        r" & & \multicolumn{3}{c}{Hits of 12} & \multicolumn{3}{c}{Median evaluations} & & \\",
        r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}",
        r"Cluster & Budget & anneal & tuned & default & anneal & tuned & default & \(p_\mathrm{hits}\) & \(p_\mathrm{evals}\) \\",
        r"\midrule",
    ]
    wins = losses = ties = 0
    for s in present:
        arms = {c: cells[s].get(c, []) for c in ("anneal", "gmin", "gmin_default")}
        budget = float(next(r for rs in arms.values() for r in rs)["budget"])
        stat = {}
        for code, rs in arms.items():
            c = [cost(r) for r in rs]
            stat[code] = (sum(int(r["hit"]) for r in rs), len(rs), c,
                          min(type7(c, 0.5), budget) if c else math.nan)
            macros[f"{s}.{code}.hits"] = str(stat[code][0])
            macros[f"{s}.{code}.n"] = str(stat[code][1])
            macros[f"{s}.{code}.median"] = fmt_calls(stat[code][3])
        ref = max((c for c in ("gmin", "gmin_default") if arms[c]),
                  key=lambda c: (stat[c][0], -stat[c][3]), default=None)
        a = stat["anneal"]
        if ref and arms["anneal"]:
            g = stat[ref]
            pf = min(1.0, fisher(a[0], a[1] - a[0], g[0], g[1] - g[0]) * m)
            pm = min(1.0, mann_whitney(a[2], g[2]) * m)
            macros[f"{s}.gmin_best.hits"] = str(g[0])
            macros[f"{s}.gmin_best.arm"] = "tuned" if ref == "gmin" else "default"
            if a[0] > g[0]:
                wins += 1
            elif a[0] < g[0]:
                losses += 1
            else:
                ties += 1
        else:
            pf = pm = math.nan
        macros[f"{s}.p.hits"] = fmt_p(pf)
        macros[f"{s}.p.evals"] = fmt_p(pm)
        frac = lambda c: f"{stat[c][0]}/{stat[c][1]}" if arms[c] else "--"  # noqa: E731
        lines.append(
            f"{name(s)} & {fmt_budget(budget)} & {frac('anneal')} & {frac('gmin')} & {frac('gmin_default')} & "
            f"{fmt_calls(stat['anneal'][3])} & {fmt_calls(stat['gmin'][3])} & {fmt_calls(stat['gmin_default'][3])} & "
            f"{fmt_p(pf)} & {fmt_p(pm)} \\\\"
        )
    key = label.split("-")[-1]
    macros[f"{key}.more"] = str(wins)
    macros[f"{key}.fewer"] = str(losses)
    macros[f"{key}.equal"] = str(ties)
    macros[f"{key}.cells"] = str(len(present))
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def pooled(cells: dict, macros: dict) -> None:
    """Seed-paired totals over every cluster: anneal against each GMIN arm."""
    for scope, pick in (("all", lambda s: True), ("atomic", lambda s: not s.startswith("tip4p")),
                        ("water", lambda s: s.startswith("tip4p"))):
        systems = [s for s in cells if pick(s)]
        a = {(s, r["seed"]): int(r["hit"]) for s in systems for r in cells[s].get("anneal", [])}
        macros[f"pooled.{scope}.anneal.hits"] = str(sum(a.values()))
        macros[f"pooled.{scope}.n"] = str(len(a))
        for code in ("gmin", "gmin_default"):
            g = {(s, r["seed"]): int(r["hit"]) for s in systems for r in cells[s].get(code, [])}
            keys = set(a) & set(g)
            b = sum(1 for k in keys if a[k] and not g[k])
            c = sum(1 for k in keys if g[k] and not a[k])
            macros[f"pooled.{scope}.{code}.hits"] = str(sum(g[k] for k in keys))
            macros[f"pooled.{scope}.{code}.onlyanneal"] = str(b)
            macros[f"pooled.{scope}.{code}.onlygmin"] = str(c)
            macros[f"pooled.{scope}.{code}.p"] = fmt_p(mcnemar(b, c))


def choices_table(rows: list[dict], macros: dict) -> str:
    lines = [
        r"\begin{longtable}{@{}lrrrrrr@{}}",
        r"\caption{Settings of GMIN selected by the tuning for each cluster: displacement, target acceptance (atomic clusters) or angular displacement (water), temperature, hits of the selected setting on the eight tuning seeds, and evaluations spent on the 216 tuning runs. The default setting has grid index 13.}\label{tab:gmin-choices}\\",
        r"\toprule", r"Cluster & Index & Step & Acc./angle & \(T\) & Hits & Evaluations \\", r"\midrule", r"\endhead",
    ]
    total = 0
    for r in rows:
        third = r["accept"] or r["ostep"]
        total += int(r["tuning_calls"])
        lines.append(f"{name(r['system'])} & {r['index']} & {float(r['step']):g} & {float(third):g} & {float(r['temperature']):g} & "
                     f"{r['hits']}/{r['n']} & {fmt_calls(float(r['tuning_calls']))} \\\\")
    macros["tuning.total"] = fmt_calls(float(total))
    lines += [r"\bottomrule", r"\end{longtable}", ""]
    return "\n".join(lines)


def paired_table(rows: list[dict], key: str, with_arm: str, without_arm: str,
                 caption: str, macros: dict) -> str:
    by: dict = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        by[r["system"]][r["arm"]][r["seed"]] = r
    order = [s for s in ATOMIC + ["lj55"] if s in by] + sorted(s for s in by if s not in ATOMIC + ["lj55"])
    lines = [
        r"\begin{table}", rf"\caption{{{caption}}}", rf"\label{{tab:{key}}}", r"\centering", r"\small",
        r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
        r"Cluster & Budget & With & Without & Only with & Only without & \(p\) \\", r"\midrule",
    ]
    tw = to = tb = tc = tn = 0
    for s in order:
        w, o = by[s].get(with_arm, {}), by[s].get(without_arm, {})
        seeds = sorted(set(w) & set(o))
        if not seeds:
            continue
        hw = sum(int(w[x]["hit"]) for x in seeds)
        ho = sum(int(o[x]["hit"]) for x in seeds)
        b = sum(1 for x in seeds if int(w[x]["hit"]) and not int(o[x]["hit"]))
        c = sum(1 for x in seeds if int(o[x]["hit"]) and not int(w[x]["hit"]))
        p = mcnemar(b, c)
        n = len(seeds)
        tw, to, tb, tc, tn = tw + hw, to + ho, tb + b, tc + c, tn + n
        for k, v in (("with", hw), ("without", ho), ("onlywith", b), ("onlywithout", c), ("n", n)):
            macros[f"{key}.{s}.{k}"] = str(v)
        macros[f"{key}.{s}.p"] = fmt_p(p)
        for lab, d in (("with", w), ("without", o)):
            hh = [float(d[x]["calls_to_hit"]) for x in seeds if int(d[x]["hit"])]
            macros[f"{key}.{s}.{lab}.median"] = fmt_calls(type7(hh, 0.5) if hh else math.nan)
        budget = float(w[seeds[0]]["budget"])
        lines.append(f"{name(s)} & {fmt_budget(budget)} & {hw}/{n} & {ho}/{n} & {b} & {c} & {fmt_p(p)} \\\\")
    for k, v in (("with", tw), ("without", to), ("onlywith", tb), ("onlywithout", tc), ("n", tn)):
        macros[f"{key}.pooled.{k}"] = str(v)
    macros[f"{key}.pooled.p"] = fmt_p(mcnemar(tb, tc))
    lines += [r"\midrule", f"All & & {tw}/{tn} & {to}/{tn} & {tb} & {tc} & {fmt_p(mcnemar(tb, tc))} \\\\",
              r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


ARMS = {
    "info_rl": "Unit-free", "info_rl_fixed_t": "Fixed temperature", "recommended": "Recommended",
    "info_rl_uniform": "Uniform move choice", "info_rl_thompson": "Depth posterior move choice",
    "info_rl_no_renyi": "No descriptor repulsion", "info_rl_no_voi": "No screening",
}
SUITE_SYS = {"LJ38": r"LJ\(_{38}\)", "LJ55": r"LJ\(_{55}\)", "TIP4P_8": r"(H\(_2\)O)\(_8\)", "TIP4P_12": r"(H\(_2\)O)\(_{12}\)"}


def hits_median(rows: list[dict]) -> tuple[int, int, float]:
    h = [float(r["calls_to_hit"] or r["calls"]) for r in rows if int(r["hit"])]
    return len(h), len(rows), (type7(h, 0.5) if h else math.nan)


def suite_b_table(rows: list[dict], macros: dict) -> str:
    by: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[float(r["alpha"])][r["arm"]].append(r)
    arms = ["info_rl", "info_rl_fixed_t", "recommended"]
    lines = [
        r"\begin{table}",
        r"\caption{LJ\(_{38}\) with the energy replaced by \(\alpha E+\gamma\), budget \(4\times 10^{5}\) evaluations, twelve seeds for each row. Hits and, in parentheses, the median number of evaluations to the hit over the runs that hit. Fixed temperature is the unit-free configuration with its temperature held at 0.8.}",
        r"\label{tab:suiteb}", r"\centering", r"\small", r"\begin{tabular}{@{}llll@{}}", r"\toprule",
        r"\(\alpha\) & Unit-free & Fixed temperature & Recommended \\", r"\midrule",
    ]
    for alpha in sorted(by):
        e = round(math.log10(alpha))
        cells = []
        for arm in arms:
            h, n, med = hits_median(by[alpha][arm])
            macros[f"suiteb.{arm}.e{e}.hits"] = str(h)
            macros[f"suiteb.{arm}.e{e}.median"] = fmt_calls(med)
            cells.append(f"{h}/{n} ({fmt_calls(med)})")
        lab = "1" if e == 0 else rf"\(10^{{{e}}}\)"
        lines.append(f"{lab} & " + " & ".join(cells) + r" \\")
    for arm in arms:
        tot = [r for a in by for r in by[a][arm]]
        macros[f"suiteb.{arm}.all.hits"] = str(sum(int(r["hit"]) for r in tot))
        macros[f"suiteb.{arm}.all.n"] = str(len(tot))
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def suite_a_table(rows: list[dict], macros: dict) -> str:
    by: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["arm"] in ARMS:
            by[r["system"]][r["arm"]].append(r)
    lines = [
        r"\begin{table}",
        r"\caption{The unit-free configuration, the same with one part replaced or removed, and the recommended configuration, 24 seeds for each row. The median is over the runs that hit.}",
        r"\label{tab:suitea}", r"\centering", r"\small", r"\begin{tabular}{@{}llrr@{}}", r"\toprule",
        r"Cluster (budget) & Configuration & Hits & Median evaluations \\", r"\midrule",
    ]
    for s in SUITE_SYS:
        first = True
        for arm in ARMS:
            if arm not in by[s]:
                continue
            h, n, med = hits_median(by[s][arm])
            macros[f"suitea.{s.lower().replace('_', '')}.{arm}.hits"] = str(h)
            macros[f"suitea.{s.lower().replace('_', '')}.{arm}.median"] = fmt_calls(med)
            head = f"{SUITE_SYS[s]} ({fmt_budget(float(by[s][arm][0]['budget']))})" if first else ""
            first = False
            lines.append(f"{head} & {ARMS[arm]} & {h}/{n} & {fmt_calls(med)} \\\\")
        lines.append(r"\addlinespace")
    lines[-1] = r"\bottomrule"
    lines += [r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval", nargs="*", type=Path, default=[])
    ap.add_argument("--choices", nargs="*", type=Path, default=[])
    ap.add_argument("--paired", nargs="*", default=[], help="NAME=FILE.csv:WITH_ARM:WITHOUT_ARM")
    ap.add_argument("--suite-a", type=Path)
    ap.add_argument("--suite-b", type=Path)
    ap.add_argument("--pins", nargs="*", default=[], help="KEY=VALUE written as a macro")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    macros: dict[str, str] = {}
    tables = args.out / "tables"
    tables.mkdir(parents=True, exist_ok=True)

    if args.eval:
        cells = summarise_eval(read(args.eval))
        pooled(cells, macros)
        water = sorted((s for s in cells if s.startswith("tip4p")), key=lambda s: int("".join(ch for ch in s if ch.isdigit())))
        note = (" The three columns are anneal, GMIN at the settings selected by the tuning, and GMIN at its default settings,"
                " twelve seeds each from the same starting structures, charged one evaluation"
                " for each call that returns the energy and the forces. The median counts a miss at the budget."
                r" \(p_\mathrm{hits}\) is Fisher's exact test and \(p_\mathrm{evals}\) the Mann--Whitney test, anneal against"
                " the GMIN column with more hits, both two-sided and multiplied by the number of rows.")
        (tables / "tuned_atomic.tex").write_text(tuned_table(
            cells, ATOMIC, "tab:tuned-atomic",
            "anneal with the recommended configuration and GMIN, atomic clusters." + note, macros))
        (tables / "tuned_water.tex").write_text(tuned_table(
            cells, water, "tab:tuned-water",
            "anneal with the recommended rigid-molecule configuration and GMIN, rigid TIP4P water." + note, macros))

    for spec in args.paired:
        key, rest = spec.split("=", 1)
        path, with_arm, without_arm = rest.split(":")
        captions = {
            "movechoice": "The recommended configuration with the move chosen from the posterior over depths (With) and uniformly at random (Without), on the same seeds and starting structures.",
            "symmetry": "The recommended configuration with (With) and without (Without) the symmetry proposals, on the same seeds and starting structures.",
        }
        cap = captions.get(key, key) + r" \(p\) is the two-sided exact McNemar test on the seeds that one arm alone hits."
        (tables / f"{key}.tex").write_text(paired_table(read([Path(path)]), key, with_arm, without_arm, cap, macros))

    if args.choices:
        (tables / "gmin_choices.tex").write_text(choices_table(read(args.choices), macros))
    if args.suite_b:
        (tables / "suite_b.tex").write_text(suite_b_table(read([args.suite_b]), macros))
    if args.suite_a:
        (tables / "suite_a.tex").write_text(suite_a_table(read([args.suite_a]), macros))

    for pin in args.pins:
        k, v = pin.split("=", 1)
        macros[k] = v

    with open(args.out / "results_macros.tex", "w") as fh:
        fh.write("% Written by scripts/results_macros.py. Do not edit.\n")
        for k in sorted(macros):
            fh.write(rf"\expandafter\def\csname res@{k}\endcsname{{{macros[k]}}}" + "\n")
    print(f"{len(macros)} macros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
