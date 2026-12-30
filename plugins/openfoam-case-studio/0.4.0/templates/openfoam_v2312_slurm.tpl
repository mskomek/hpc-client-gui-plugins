#!/bin/bash
#SBATCH --job-name=openfoam-v2312
#SBATCH --nodes={{nodes}}
#SBATCH --ntasks={{ntasks}}
#SBATCH --time={{time_limit}}
#SBATCH --output=slurm-%j.out
#SBATCH --error=slurm-%j.err

# Draft only. Review local cluster policy, module names, and account limits.
# Uncomment a site-approved module load command after checking local documentation.
# module load openfoam/v2312
set -eo pipefail

if [[ -z "${WM_PROJECT_DIR:-}" ]]; then
    echo "Load the site-approved OpenFOAM environment before this script." >&2
    exit 2
fi
source "$WM_PROJECT_DIR/etc/bashrc"

if [[ ! -f Allrun ]]; then
    echo "Allrun is missing. Generate it in OpenFOAM Case Studio first." >&2
    exit 2
fi

exec bash ./Allrun
