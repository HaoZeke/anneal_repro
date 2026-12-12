#!/bin/bash
#SBATCH -J jcim-default
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=200M
#SBATCH -t 02:30:00
#SBATCH --array=1-21%4
#SBATCH -o $CAMPAIGN/slurm-logs/default-%a-%A.out
# GMIN default-input arm. Array index N is line N of cells.txt (lj38 first).
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
cell=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$C/cells.txt")
exec bash "$C/run-default.sh" "$cell"
