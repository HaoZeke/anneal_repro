#!/bin/bash
#SBATCH -J jcim-cell
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=200M
#SBATCH -t 02:30:00
#SBATCH --array=2-21%14
#SBATCH -o $CAMPAIGN/slurm-logs/cell-%a-%A.out
# Array index N is line N of cells.txt (line 1, lj38, is the gate job).
C=$HOME/var/scratch/2026-12/anneal-jcim-campaign
cell=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$C/cells.txt")
exec bash "$C/run-cell.sh" "$cell"
