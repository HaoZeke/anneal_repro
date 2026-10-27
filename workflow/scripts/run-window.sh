#!/bin/bash
# One water head-to-head window: 32 seeds, default anneal, CREST, opt-in.
# The CPU is the first free id in 0-7. It is not seed modulo 8.
set -u
ROOT=${1:?output root}
START=${2:?start xyz}
HERE=$(cd "$(dirname "$0")" && pwd)
BIN=${WATER_BIN:?}
CREST=${CREST_BIN:?}
: "${RGPOT_XTB_ENGINE:?}"
: "${WATER_ISOMER_DIR:?}"
: "${TBLITE_BUILD:?}"
: "${WATER_LD_LIBRARY_PATH:?}"
: "${WATER_LIBCREST:?}"
: "${WATER_LIBTBLITE:?}"
: "${WATER_LIBIRA:?}"
SPLIT=$HERE/split_trj.py
CREST_LD="${WATER_LD_LIBRARY_PATH}:$(dirname "$CREST")"

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export RAYON_NUM_THREADS=1
export RGPOT_XTB_ENGINE WATER_ISOMER_DIR TBLITE_BUILD
unset PAPER_SMOKE || true
unset ASE_PYTHON || true
unset WATER_FORCE_BUDGET || true
unset WATER_WITNESS_TRIPLETON || true
unset WATER_GOFEE_DIR || true
unset SOAP_CACHE_STATS || true

mkdir -p "$ROOT/anneal/logs" "$ROOT/anneal/geom" \
  "$ROOT/anneal-tripleton/logs" "$ROOT/anneal-tripleton/geom" \
  "$ROOT/crest" "$ROOT/campaign"
: > "$ROOT/campaign/schedule.tsv"
date -u +%Y-%m-%dT%H:%M:%S.%NZ > "$ROOT/campaign/start.txt"
{
  sha256sum "$BIN" "$CREST" \
    "$WATER_LIBCREST" \
    "$WATER_LIBTBLITE" \
    "$RGPOT_XTB_ENGINE" \
    "$WATER_LIBIRA" \
    "$START"
} > "$ROOT/campaign/sha256.txt"

STOP="$ROOT/campaign/sampler.stop"
rm -f "$STOP"
python3 - "$ROOT/campaign/threads.tsv" "$STOP" << 'PY' &
import os, sys, time
out, stop = sys.argv[1], sys.argv[2]
handle = open(out, "w")
wanted = {"water_hexamer", "crest", "date"}
while not os.path.exists(stop):
    now = time.time()
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            comm = open(f"/proc/{name}/comm").read().strip()
            if comm not in wanted:
                continue
            threads = ""
            for line in open(f"/proc/{name}/status"):
                if line.startswith("Threads:"):
                    threads = line.split()[1]
                    break
        except OSError:
            continue
        handle.write(f"{now:.6f} {comm} {threads}\n")
    handle.flush()
    time.sleep(0.05)
handle.close()
PY
SAMPLER=$!

declare -a SLOT
for c in 0 1 2 3 4 5 6 7; do
  SLOT[$c]=""
done

acquire() {
  while true; do
    for c in 0 1 2 3 4 5 6 7; do
      local pid="${SLOT[$c]}"
      if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
        if [[ -n "$pid" ]]; then
          wait "$pid" || true
        fi
        echo "$c"
        return
      fi
    done
    sleep 0.02
  done
}

record() {
  flock -x "$ROOT/campaign/schedule.lock" \
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$@" >> "$ROOT/campaign/schedule.tsv"
}

run_anneal() {
  local cpu=$1 seed=$2 arm=$3 witness=$4
  local dir="$ROOT/$arm"
  local start end start_iso end_iso status
  echo "$cpu" > "$dir/logs/seed-$seed.cpu"
  start=$(date +%s.%N)
  start_iso=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
  set +e
  env \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
    RGPOT_XTB_ENGINE="$RGPOT_XTB_ENGINE" \
    WATER_ISOMER_DIR="$WATER_ISOMER_DIR" \
    TBLITE_BUILD="$TBLITE_BUILD" \
    LD_LIBRARY_PATH="$WATER_LD_LIBRARY_PATH" \
    WATER_SEED_COUNT=1 WATER_SEED_FIRST="$seed" \
    WATER_GEOM_DIR="$dir/geom" PAPER_OUT="$dir/seed-$seed.txt" \
    WATER_START_XYZ="$START" WATER_POLISH_EXTERNAL=1 CREST_BIN="$CREST" \
    ${witness:+WATER_WITNESS_TRIPLETON=1} \
    taskset -c "$cpu" "$BIN" gfn2 good_turing \
    > "$dir/logs/seed-$seed.log" 2> "$dir/logs/seed-$seed.err"
  status=$?
  set -e
  end=$(date +%s.%N)
  end_iso=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
  record "$arm" "$seed" "$cpu" "$start" "$end" "$status" "$start_iso" "$end_iso"
}

run_crest() {
  local cpu=$1 seed=$2
  local dir="$ROOT/crest/run-$seed"
  local start end start_iso end_iso status t0 t1
  mkdir -p "$dir"
  cp "$START" "$dir/water.xyz"
  echo 4000 > "$dir/engrad_cap.txt"
  echo "$cpu" > "$dir/cpu"
  start=$(date +%s.%N)
  start_iso=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
  set +e
  t0=$(date +%s.%N)
  cd "$dir"
  env \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
    LD_LIBRARY_PATH="$CREST_LD" \
    CREST_ENGRAD_CAP=4000 \
    taskset -c "$cpu" "$CREST" water.xyz -T 1 \
    > "$dir/crest.log" 2> "$dir/crest.err"
  status=$?
  t1=$(date +%s.%N)
  awk -v a="$t0" -v b="$t1" 'BEGIN { printf "WALL %.6f\n", b - a }' > "$dir/wall.txt"
  python3 "$SPLIT" "$dir/crest_dynamics.trj" "$dir/frames" "$dir/nframes.txt"
  env -u WATER_START_XYZ -u WATER_POLISH_EXTERNAL -u CREST_BIN \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
    RGPOT_XTB_ENGINE="$RGPOT_XTB_ENGINE" \
    WATER_ISOMER_DIR="$WATER_ISOMER_DIR" \
    TBLITE_BUILD="$TBLITE_BUILD" \
    LD_LIBRARY_PATH="$CREST_LD" \
    CREST_ENGRAD_CAP=4000 WATER_GOFEE_DIR="$dir/frames" \
    WATER_FORCE_BUDGET=1 WATER_SEED_FIRST=0 WATER_SEED_COUNT=1 \
    PAPER_OUT="$dir/score.txt" \
    taskset -c "$cpu" "$BIN" gfn2 good_turing \
    > "$dir/class.log" 2> "$dir/class.err"
  set -e
  echo "$status" > "$dir/exit.txt"
  end=$(date +%s.%N)
  end_iso=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)
  record crest "$seed" "$cpu" "$start" "$end" "$status" "$start_iso" "$end_iso"
}

launch() {
  local kind=$1 seed=$2
  local cpu
  cpu=$(acquire)
  if [[ "$kind" == "anneal" ]]; then
    run_anneal "$cpu" "$seed" anneal "" &
  elif [[ "$kind" == "optin" ]]; then
    run_anneal "$cpu" "$seed" anneal-tripleton 1 &
  else
    run_crest "$cpu" "$seed" &
  fi
  SLOT[$cpu]=$!
}

for seed in $(seq 0 31); do
  launch anneal "$seed"
  launch crest "$seed"
  launch optin "$seed"
done

for c in 0 1 2 3 4 5 6 7; do
  if [[ -n "${SLOT[$c]}" ]]; then
    wait "${SLOT[$c]}" || true
  fi
done

touch "$STOP"
wait "$SAMPLER" || true
date -u +%Y-%m-%dT%H:%M:%S.%NZ > "$ROOT/campaign/end.txt"
python3 - "$ROOT/campaign/schedule.tsv" "$ROOT/campaign/overlap.txt" << 'PY'
import sys
rows = []
for line in open(sys.argv[1]):
    kind, seed, cpu, start, end, status, start_iso, end_iso = line.rstrip("\n").split("\t")
    rows.append((kind, int(seed), int(cpu), float(start), float(end), int(status), start_iso, end_iso))
conflicts = []
by_cpu = {}
for row in rows:
    by_cpu.setdefault(row[2], []).append(row)
for cpu, group in sorted(by_cpu.items()):
    group.sort(key=lambda item: (item[3], item[4]))
    previous = None
    for row in group:
        if previous is not None and row[3] < previous[4]:
            conflicts.append((cpu, previous, row))
        previous = row
out = open(sys.argv[2], "w")
out.write(f"jobs {len(rows)}\n")
out.write(f"conflicts {len(conflicts)}\n")
if rows:
    out.write(f"first {min(row[6] for row in rows)}\n")
    out.write(f"last {max(row[7] for row in rows)}\n")
nonzero = [row for row in rows if row[5] != 0]
out.write(f"nonzero_exits {len(nonzero)}\n")
for row in nonzero:
    out.write(f"exit {row[0]} {row[1]} {row[5]}\n")
out.close()
PY
