#!/bin/bash
# Merge the per-cell files and write the report. Reads only; run in the login shell.
#   results/rows.csv            every evaluation row, cells in panel order
#   results/rows-default.csv    GMIN default-input rows, code gmin_default (not in the report)
#   results/tuning-rows.csv     every tuning row (GMIN arm only)
#   results/tuning-choice.csv   chosen GMIN input per cell (GMIN arm only)
#   results/summary.csv, aa.csv, README.md   what `tuned.py --report` writes
#   results/anneal-summary.csv  per-cell anneal figures, written by this script
set -euo pipefail
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
R=$C/results
REP=$C/report-root
mkdir -p "$R"
test -e "$REP/.git" || git -C "$C/src" worktree add --detach "$REP" HEAD
merge() { # merge <out> <per-cell relative path>
  local out=$1 rel=$2 first=1
  : > "$out"
  while read -r cell; do
    f=$C/cells/$cell/$rel
    [[ -s $f ]] || continue
    if (( first )); then cat "$f" >> "$out"; first=0; else tail -n +2 "$f" >> "$out"; fi
  done < "$C/cells.txt"
}
merge "$R/rows.csv" rows.csv
merge "$R/rows-default.csv" rows-default.csv
merge "$R/tuning-rows.csv" root/bench/gmin-tuned/tuning-rows.csv
merge "$R/tuning-choice.csv" root/bench/gmin-tuned/tuning-choice.csv
mkdir -p "$R/inputs"
while read -r cell; do
  f=$C/cells/$cell/root/bench/gmin-tuned/inputs/$cell.data
  [[ -s $C/cells/$cell/root/bench/gmin-tuned/tuning-choice.csv && -s $f ]] && cp -f "$f" "$R/inputs/"
done < "$C/cells.txt"
if [[ -s $R/tuning-choice.csv ]]; then cp -f "$R/tuning-choice.csv" "$REP/bench/gmin-tuned/tuning-choice.csv"; fi
git -C "$REP" checkout -q -- bench/gmin-tuned/README.md
(cd "$REP" && /usr/bin/python3 scripts/gmin_panel/tuned.py --root "$REP" --rows "$R/rows.csv" \
  --summary "$R/summary.csv" --aa-csv "$R/aa.csv" --report)
cp -f "$REP/bench/gmin-tuned/README.md" "$R/README.md"
/usr/bin/python3 - "$R/rows.csv" "$R/anneal-summary.csv" <<'PY'
import csv, statistics, sys
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["code"] == "anneal"]
cells = list(dict.fromkeys(r["system"] for r in rows))
with open(sys.argv[2], "w", newline="") as h:
    w = csv.writer(h, lineterminator="\n")
    w.writerow(["system", "budget", "n", "hits", "calls_median", "calls_to_hit_median_over_all",
                "calls_to_hit_median_over_hits", "best_median", "best_min", "wall_median_s", "code_revision"])
    for c in cells:
        g = [r for r in rows if r["system"] == c]
        hit = [float(r["calls_to_hit"]) for r in g if r["hit"] == "1"]
        w.writerow([c, g[0]["budget"], len(g), len(hit),
                    statistics.median(float(r["calls"]) for r in g),
                    statistics.median(float(r["calls_to_hit"]) for r in g),
                    statistics.median(hit) if hit else "",
                    f'{statistics.median(float(r["best"]) for r in g):.10f}',
                    f'{min(float(r["best"]) for r in g):.10f}',
                    f'{statistics.median(float(r["wall_s"]) for r in g):.3f}',
                    g[0]["code_revision"]])
print(open(sys.argv[2]).read())
PY
/usr/bin/python3 "$C/final-table.py"
