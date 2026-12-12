#!/bin/bash
#SBATCH -J jcim-aa-lj38
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=200M
#SBATCH -t 00:30:00
#SBATCH -o $CAMPAIGN/slurm-logs/aa-lj38-%j.out
# Same-binary GMIN A/A noise block on LJ38, submitted to run after every cell.
export JCIM_AA=1
exec bash "$HOME/var/scratch/2026-12/anneal-jcim-campaign/run-cell.sh" lj38
