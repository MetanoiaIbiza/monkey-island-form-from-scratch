#!/bin/bash
# run.sh b|n|ns|f|fs script.py args : b = Blender python in a machine slot, f = numpy/cv2 python (light, no slot), fs = numpy/cv2 python in a slot
set -o pipefail; A=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); S=$(cd "$A/../../.." && pwd); cd $A; export PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=$A/wip/nbcache; m=$1; shift; s=src/$1; shift
case $m in n) nice -n 5 $S/bl/venv/bin/python $s "$@";; ns) nice -n 5 $S/tools/slot $S/bl/venv/bin/python $s "$@";; b) nice -n 5 $S/tools/slot $S/bl/venv/bin/python $s "$@";; bl) nice -n 5 $S/bl/venv/bin/python $s "$@";; f) nice -n 5 $S/fit/venv/bin/python $s "$@";; fs) nice -n 5 $S/tools/slot $S/fit/venv/bin/python $s "$@";; esac 2>&1 | { grep -vE "INFO|OBJ import|WARNING" || true; }
