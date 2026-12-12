#!/bin/bash
#SBATCH -J jcim-lj38
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=200M
#SBATCH -t 00:30:00
#SBATCH -o $CAMPAIGN/slurm-logs/cell-lj38-%j.out
exec bash "$HOME/var/scratch/2026-12/anneal-jcim-campaign/run-cell.sh" lj38
