#!/bin/bash
#SBATCH -J jr-lib
#SBATCH -c 1
#SBATCH --mem=2G
#SBATCH -t 04:00:00
#SBATCH -o /path/to/campaign/logs/lib-%A_%a.out
set -u
L=$(sed -n "${SLURM_ARRAY_TASK_ID}p" /path/to/campaign/sbatch/lib-tasks.txt)
set -- $L
export RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1
O=/path/to/campaign/results/lib/$8-$6-s$5
cd /path/to/campaign/src
/path/to/campaign/bin/unpatched/h2h_seed $1 $2 $3 $4 $5 $6 $7 $O > $O.row 2> $O.err
echo "exit=$?" >> $O.row
