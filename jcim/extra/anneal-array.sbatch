#!/bin/bash
#SBATCH -J jr-run
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=500M
#SBATCH -t 02:30:00
#SBATCH -o /path/to/campaign/logs/run-%A_%a.out
# Array index N is line N of tasks.txt: "<variant> <cell> <first seed> <last seed>".
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
read -r variant cell first last < <(sed -n "${SLURM_ARRAY_TASK_ID}p" "$S/sbatch/${TASKS:-tasks.txt}")
echo "task=$SLURM_ARRAY_TASK_ID $variant $cell $first-$last host=$(hostname) cpus=$(taskset -cp $$ | sed 's/.*: //') start=$(date -u +%FT%TZ)"
sha256sum "$S"/bin/unpatched/* "$S"/bin/patched/*
git -C "$S/src" rev-parse HEAD
git -C "$S/src" status --porcelain | wc -l
fail=0
for seed in $(seq "$first" "$last"); do
  bash "$S/sbatch/run-one.sh" "$variant" "$cell" "$seed" || { echo "FAILED $variant $cell $seed"; fail=1; }
done
echo "end=$(date -u +%FT%TZ) memory_peak_bytes=$(cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.peak 2>/dev/null || echo unknown)"
exit $fail
