#!/bin/bash
#SBATCH -J jr-analysis
#SBATCH -p cpu
#SBATCH -c 1
#SBATCH --mem=2500M
#SBATCH -t 00:40:00
#SBATCH -o /path/to/campaign/logs/analysis-%x-%j.out
# analysis.sbatch <structures|minima|ase|slab>
set -uo pipefail
S=$HOME/var/scratch/2026-12/anneal-jcim-rebuild
export UV_CACHE_DIR=$S/work/uv-cache UV_PYTHON_INSTALL_DIR=$S/work/uv-python
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
UV="$HOME/.local/bin/uv run --no-project --python 3.12"
cd "$S"
case $1 in
  structures) $UV --with pymatgen --with numpy python sbatch/collect_structures.py "$S" ;;
  minima)     $UV --with numpy python sbatch/summarize_minima.py "$S" ;;
  ase)        $UV python sbatch/collect_ase.py "$S" ;;
  slab)       $UV python sbatch/collect_slab.py "$S" ;;
esac
echo "rc=$?"
