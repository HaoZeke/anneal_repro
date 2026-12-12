#!/usr/bin/env python3
"""Tables and macros for the library-interface runs, the ASE comparison,
the structures found and the minima visited.

    extra_tables.py --lib lib_rows.csv --campaign rows.csv [rows-default.csv] [--lattice lattice_step_rows.csv]
                    --ase ase_rows.csv --cells cells.csv
                    --minima minima_summary.csv --out DIR

Row files have the columns system, code, seed, budget, hit and either
evals_to_hit or calls_to_hit.
Writes DIR/tables/{library,ase,structures,minima,lattice_step}.tex and
DIR/results_extra.tex.  Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

NAME = {
    "lj38": r"LJ\(_{38}\)",
    "lj75": r"LJ\(_{75}\)",
    "lj98": r"LJ\(_{98}\)",
    "lj104": r"LJ\(_{104}\)",
    "m80r6": r"M\(_{80}\), \(\rho=6\)",
    "m80r14": r"M\(_{80}\), \(\rho=14\)",
    "au38": r"Au\(_{38}\)",
    "tip4p8": r"(H\(_2\)O)\(_{8}\)",
    "tip4p12": r"(H\(_2\)O)\(_{12}\)",
    "tip4p16": r"(H\(_2\)O)\(_{16}\)",
    "tip4p20": r"(H\(_2\)O)\(_{20}\)",
    "tip4p21": r"(H\(_2\)O)\(_{21}\)",
}
PAIR = ["lj38", "lj75", "lj98", "lj104", "m80r6", "m80r14"]
GROUP = {
    "Oh": r"\(O_h\)", "D5h": r"\(D_{5h}\)", "Td": r"\(T_d\)", "C2v": r"\(C_{2v}\)",
    "Cs": r"\(C_s\)", "C1": r"\(C_1\)", "S4": r"\(S_4\)", "D2": r"\(D_2\)",
}


def truthy(text: str) -> bool:
    return text.strip().lower() in {"1", "true"}


def type7(values: list[float], p: float = 0.5) -> float:
    s = sorted(values)
    h = (len(s) - 1) * p
    lo = math.floor(h)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (h - lo) * (s[hi] - s[lo])


def fisher(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test for the table [[a, b], [c, d]]."""
    n = a + b + c + d
    row, col = a + b, a + c

    def prob(x: int) -> float:
        return math.comb(col, x) * math.comb(n - col, row - x) / math.comb(n, row)

    observed = prob(a)
    lo, hi = max(0, row - (n - col)), min(row, col)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9)))


def mcnemar(only_a: int, only_b: int) -> float:
    n = only_a + only_b
    if n == 0:
        return 1.0
    k = min(only_a, only_b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


def fmt_int(value: float) -> str:
    return f"{int(round(value)):,}".replace(",", r"\,")


def fmt_p(p: float) -> str:
    if p >= 0.995:
        return "1"
    if p >= 0.01:
        return f"{p:.2f}"
    mant, exp = f"{p:.1e}".split("e")
    return rf"\({mant}\times10^{{{int(exp)}}}\)"


def load(paths: list[Path]) -> dict[tuple[str, str], dict[int, tuple[bool, float]]]:
    table: dict[tuple[str, str], dict[int, tuple[bool, float]]] = defaultdict(dict)
    for path in paths:
        with path.open() as handle:
            for row in csv.DictReader(handle):
                hit = truthy(row["hit"])
                spent = row.get("evals_to_hit") or row["calls_to_hit"]
                cost = float(spent) if hit else float(row["budget"])
                table[(row["system"], row["code"])][int(row["seed"])] = (hit, cost)
    return table


def cell(runs: dict[int, tuple[bool, float]]) -> tuple[int, int, float]:
    hits = sum(1 for hit, _ in runs.values() if hit)
    return hits, len(runs), type7([cost for _, cost in runs.values()])


def median_text(hits: int, runs: int, median: float) -> str:
    return fmt_int(median) if 2 * hits > runs else "--"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--campaign", type=Path, nargs="+", required=True)
    parser.add_argument("--ase", type=Path, required=True)
    parser.add_argument("--cells", type=Path, required=True)
    parser.add_argument("--minima", type=Path, required=True)
    parser.add_argument("--lattice", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    (args.out / "tables").mkdir(parents=True, exist_ok=True)
    macros: dict[str, str] = {}

    lib = load([args.lib])
    camp = load(args.campaign)
    ase = load([args.ase])

    # Library interface against the driver and the better GMIN input.
    lines = [
        r"\begin{table}",
        r"\caption{Lennard-Jones and Morse clusters searched through the library interface, in which the two-phase relaxation of Section~\ref{sec:symmetry} is active below 98 atoms, with twelve runs for each entry. Recommended and base are \texttt{Config::recommended} and \texttt{Config::for\_cluster} of anneal; driver is the recommended configuration as run in Table~\ref{tab:tuned-atomic}, and GMIN is the better of its tuned and default inputs from that table. Medians are numbers of evaluations with a miss counted at the budget, given when more than half of the runs succeed. \(p\) is from Fisher's exact test between the recommended library runs and GMIN, multiplied by the number of rows.}",
        r"\label{tab:library}",
        r"\footnotesize\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{lrrrrrrrrr}",
        r"\toprule",
        r" & \multicolumn{2}{c}{recommended} & \multicolumn{2}{c}{base} & \multicolumn{2}{c}{driver} & \multicolumn{2}{c}{GMIN} & \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
        r"cluster & hits & median & hits & median & hits & median & hits & median & \(p\) \\",
        r"\midrule",
    ]
    total = defaultdict(int)
    only_lib = only_gmin = only_lib_drv = only_drv = 0
    more = equal = fewer = 0
    for system in PAIR:
        rec = lib[(system, "lib_recommended")]
        base = lib[(system, "lib_base")]
        drv = camp[(system, "anneal")]
        tuned, default = camp[(system, "gmin")], camp[(system, "gmin_default")]
        gmin = tuned if cell(tuned)[0] >= cell(default)[0] else default
        h_rec, n_rec, m_rec = cell(rec)
        h_base, n_base, m_base = cell(base)
        h_drv, n_drv, m_drv = cell(drv)
        h_g, n_g, m_g = cell(gmin)
        p = min(1.0, len(PAIR) * fisher(h_rec, n_rec - h_rec, h_g, n_g - h_g))
        lines.append(
            f"{NAME[system]} & {h_rec}/{n_rec} & {median_text(h_rec, n_rec, m_rec)} & "
            f"{h_base}/{n_base} & {median_text(h_base, n_base, m_base)} & "
            f"{h_drv}/{n_drv} & {median_text(h_drv, n_drv, m_drv)} & "
            f"{h_g}/{n_g} & {median_text(h_g, n_g, m_g)} & {fmt_p(p)} \\\\"
        )
        for key, (h, n, m) in (("rec", (h_rec, n_rec, m_rec)), ("base", (h_base, n_base, m_base)),
                               ("driver", (h_drv, n_drv, m_drv)), ("gmin", (h_g, n_g, m_g))):
            macros[f"lib.{system}.{key}.hits"] = str(h)
            macros[f"lib.{system}.{key}.n"] = str(n)
            macros[f"lib.{system}.{key}.median"] = median_text(h, n, m)
            total[f"{key}.hits"] += h
            total[f"{key}.n"] += n
        macros[f"lib.{system}.p"] = fmt_p(p)
        more += h_rec > h_g
        equal += h_rec == h_g
        fewer += h_rec < h_g
        for seed, (hit, _) in rec.items():
            if seed in gmin:
                only_lib += hit and not gmin[seed][0]
                only_gmin += gmin[seed][0] and not hit
            if seed in drv:
                only_lib_drv += hit and not drv[seed][0]
                only_drv += drv[seed][0] and not hit
    lines += [
        r"\midrule",
        f"all & {total['rec.hits']}/{total['rec.n']} & & {total['base.hits']}/{total['base.n']} & & "
        f"{total['driver.hits']}/{total['driver.n']} & & {total['gmin.hits']}/{total['gmin.n']} & & \\\\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]
    (args.out / "tables" / "library.tex").write_text("\n".join(lines) + "\n")
    for key, value in total.items():
        macros[f"lib.pooled.{key}"] = str(value)
    macros["lib.more"], macros["lib.equal"], macros["lib.fewer"] = str(more), str(equal), str(fewer)
    macros["lib.pooled.gmin.onlylib"] = str(only_lib)
    macros["lib.pooled.gmin.onlygmin"] = str(only_gmin)
    macros["lib.pooled.gmin.p"] = fmt_p(mcnemar(only_lib, only_gmin))
    macros["lib.pooled.driver.onlylib"] = str(only_lib_drv)
    macros["lib.pooled.driver.onlydriver"] = str(only_drv)
    macros["lib.pooled.driver.p"] = fmt_p(mcnemar(only_lib_drv, only_drv))

    # ASE basin hopping and minima hopping.
    best: dict[tuple[str, str], float] = {}
    stopped: dict[tuple[str, str], int] = defaultdict(int)
    with args.ase.open() as handle:
        for row in csv.DictReader(handle):
            key = (row["system"], row["code"])
            best[key] = min(best.get(key, math.inf), float(row["best"]))
            stopped[key] += row.get("stop", "budget") == "wall"
    reference = {}
    with args.cells.open() as handle:
        cells = {row["system"]: row for row in csv.DictReader(handle)}
    for system, row in cells.items():
        reference[system] = float(row["reference"])
    lines = [
        r"\begin{table}",
        r"\caption{Basin hopping and minima hopping of the Atomic Simulation Environment (version 3.29.0) at their default settings, from random starting structures and with the budgets of Table~\ref{tab:tuned-atomic}, twelve runs each. The last column repeats the recommended library runs of Table~\ref{tab:library}. Lowest is the lowest energy of any run above the global minimum, in units of the pair well depth. The minima hopping runs for 75 and 98 atoms were stopped by a limit on the elapsed time before the budget was spent, and their entries are lower bounds on what the method reaches at the budget.}",
        r"\label{tab:ase}",
        r"\small",
        r"\begin{tabular}{lrrrrr}",
        r"\toprule",
        r" & \multicolumn{2}{c}{basin hopping} & \multicolumn{2}{c}{minima hopping} & anneal \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
        r"cluster & hits & lowest & hits & lowest & hits \\",
        r"\midrule",
    ]
    for system in ("lj38", "lj75", "lj98"):
        entries = []
        for code in ("ase_bh", "ase_mh"):
            h, n, _ = cell(ase[(system, code)])
            gap = best[(system, code)] - reference[system]
            mark = r"\(^{a}\)" if stopped[(system, code)] else ""
            entries.append(f"{h}/{n}{mark} & {gap:.4f}")
            macros[f"ase.{system}.{code}.hits"] = str(h)
            macros[f"ase.{system}.{code}.gap"] = f"{gap:.4f}"
            macros[f"ase.{system}.{code}.wall"] = str(stopped[(system, code)])
        h_rec, n_rec, _ = cell(lib[(system, "lib_recommended")])
        lines.append(f"{NAME[system]} & {entries[0]} & {entries[1]} & {h_rec}/{n_rec} \\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        "",
        r"\footnotesize \(^{a}\) stopped by the limit on elapsed time.",
        r"\end{table}",
    ]
    (args.out / "tables" / "ase.tex").write_text("\n".join(lines) + "\n")

    # Structures found.
    lines = [
        r"\begin{table}",
        r"\caption{Lowest structure found by the recommended configuration in the twelve runs of Tables~\ref{tab:tuned-atomic} and~\ref{tab:tuned-water}. \(E\) is its energy and \(\Delta\) the difference from the energy in the Cambridge Cluster Database, in reduced units for the pair potentials, eV for gold and kJ/mol for water. The point group is determined with a tolerance of 0.01 times the median nearest-neighbor distance; where a tolerance of 0.1 gives a different group it is given in parentheses.}",
        r"\label{tab:structures}",
        r"\small",
        r"\begin{tabular}{lrrl}",
        r"\toprule",
        r"cluster & \(E\) & \(\Delta\) & point group \\",
        r"\midrule",
    ]
    for system in NAME:
        if system not in cells:
            continue
        row = cells[system]
        tight, loose = row["pg_tol_0.01"], row["pg_tol_0.10"]
        group = GROUP.get(tight, tight)
        if loose != tight:
            group += f" ({GROUP.get(loose, loose)})"
        gap = float(row["lowest"]) - float(row["reference"])
        gap = 0.0 if abs(gap) < 5e-5 else gap
        lines.append(f"{NAME[system]} & {float(row['lowest']):.4f} & {gap:.4f} & {group} \\\\")
        macros[f"struct.{system}.group"] = GROUP.get(tight, tight)
        macros[f"struct.{system}.gap"] = f"{gap:.4f}"
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (args.out / "tables" / "structures.tex").write_text("\n".join(lines) + "\n")

    # Minima visited.
    groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    with args.minima.open() as handle:
        for row in csv.DictReader(handle):
            groups[(row["system"], row["variant"])].append(row)
    label = {"minima-bh": "base", "minima-rec": "recommended"}
    lines = [
        r"\begin{table}",
        r"\caption{Relaxations and distinct minima in the runs of Figure~\ref{fig:minima}, for seeds 2000 to 2002 in that order. Converged is the number of relaxations carried to convergence, and distinct the number of those that differ in energy by more than \(10^{-5}\). A run stops when it reaches the global minimum.}",
        r"\label{tab:minima}",
        r"\scriptsize\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{llrrrr}",
        r"\toprule",
        r"cluster & configuration & evaluations & relaxations & converged & distinct \\",
        r"\midrule",
    ]
    for system in ("lj38", "lj75", "lj98"):
        for variant in ("minima-bh", "minima-rec"):
            rows = sorted(groups[(system, variant)], key=lambda r: int(r["seed"]))
            def col(name: str) -> str:
                return ", ".join(fmt_int(float(r[name])) for r in rows)
            lines.append(
                f"{NAME[system]} & {label[variant]} & {col('evaluations')} & {col('relaxations_logged')} & "
                f"{col('converged_quenches')} & {col('distinct_1e-5')} \\\\"
            )
            done = sum(float(r["converged_quenches"]) for r in rows)
            logged = sum(float(r["relaxations_logged"]) for r in rows)
            macros[f"minima.{system}.{label[variant]}.completed"] = f"{100 * done / logged:.0f}"
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (args.out / "tables" / "minima.tex").write_text("\n".join(lines) + "\n")

    # Lattice body built when the search stalls, switched on and off.
    if args.lattice is not None:
        step = load([args.lattice])
        lines = [
            r"\begin{table}",
            r"\caption{The recommended configuration with (With) and without (Without) the lattice body that is built when the search stalls (Section~\ref{sec:stall}), on the same seeds and starting structures, run through the driver of Table~\ref{tab:tuned-atomic}; the last two rows are run through the library interface. The median counts a miss at the budget. Only with and only without are the seeds that one arm alone solves.}",
            r"\label{tab:lattice-step}",
            r"\small",
            r"\begin{tabular}{lrrrrrr}",
            r"\toprule",
            r" & \multicolumn{2}{c}{With} & \multicolumn{2}{c}{Without} & & \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            r"Cluster & hits & median & hits & median & Only with & Only without \\",
            r"\midrule",
        ]
        tot = defaultdict(int)
        for prefix, systems in (("step", ["lj38", "lj75", "lj98", "lj104", "m80r6", "m80r14", "au38"]),
                                ("libstep", ["lj38", "lj75"])):
            if prefix == "libstep":
                lines.append(r"\addlinespace")
            for system in systems:
                if prefix == "step":
                    with_, without = step[(system, "step_on")], step[(system, "step_off")]
                else:
                    with_, without = lib[(system, "lib_recommended")], step[(system, "lib_step_off")]
                h1, n1, m1 = cell(with_)
                h0, n0, m0 = cell(without)
                only1 = sum(1 for s in with_ if with_[s][0] and not without[s][0])
                only0 = sum(1 for s in with_ if without[s][0] and not with_[s][0])
                label = NAME[system] + (", library" if prefix == "libstep" else "")
                lines.append(
                    f"{label} & {h1}/{n1} & {median_text(h1, n1, m1)} & {h0}/{n0} & "
                    f"{median_text(h0, n0, m0)} & {only1} & {only0} \\\\"
                )
                key = f"{prefix}.{system}"
                macros[f"{key}.with"], macros[f"{key}.without"] = str(h1), str(h0)
                macros[f"{key}.with.median"] = median_text(h1, n1, m1)
                macros[f"{key}.without.median"] = median_text(h0, n0, m0)
                macros[f"{key}.onlywith"], macros[f"{key}.onlywithout"] = str(only1), str(only0)
                if prefix == "step":
                    tot["with"] += h1
                    tot["without"] += h0
                    tot["n"] += n1
        for key, value in tot.items():
            macros[f"step.pooled.{key}"] = str(value)
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
        (args.out / "tables" / "lattice_step.tex").write_text("\n".join(lines) + "\n")

    with (args.out / "results_extra.tex").open("w") as handle:
        handle.write("% Written by scripts/extra_tables.py; do not edit.\n")
        for key in sorted(macros):
            handle.write(f"\\expandafter\\def\\csname res@{key}\\endcsname{{{macros[key]}}}\n")
    print(f"{len(macros)} macros")


if __name__ == "__main__":
    main()
