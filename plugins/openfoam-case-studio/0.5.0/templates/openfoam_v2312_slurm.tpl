#!/bin/bash
#SBATCH --job-name=openfoam-v2312
#SBATCH --nodes={{nodes}}
#SBATCH --ntasks={{ntasks}}
#SBATCH --time={{time_limit}}
#SBATCH --output=slurm-%j.out
#SBATCH --error=slurm-%j.err

# Draft only. Review local cluster policy, module names, and account limits.
# TODO: set site values below after checking local cluster documentation:
# #SBATCH --account=<SITE_ACCOUNT>
# #SBATCH --partition=<SITE_PARTITION>
# module load <SITE_APPROVED_OPENFOAM_MODULE>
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
