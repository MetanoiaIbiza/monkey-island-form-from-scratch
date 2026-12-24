#!/bin/bash
# build.sh [tower] [fair] [high] [deck] [torn]     makes the pictures of the clouds, all five kinds if none is named. Everything lands in $OUT (tmp/ next to this script unless it is set)
# The towers of the game come out of tower_raw.npz, see README.md. NEW=1 calculates new ones with tower.py. PY = Python with numpy and Pillow
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="${OUT:-$HERE/tmp}"; PY="${PY:-python3}"; mkdir -p "$OUT"; cd "$OUT"
[ $# -gt 0 ] || set -- tower fair high deck torn
for n in "$@"; do
  # raw clouds, <kind>_raw.npz: light and thickness as exact numbers
  if [ "$n" = tower ] && [ -z "$NEW" ]; then cp "$HERE/tower_raw.npz" .; else "$PY" "$HERE/$n.py"; fi
  # pictures of the game, gx_sky_*.webp
  case $n in
    tower) "$PY" "$HERE/pack.py" tower; "$PY" "$HERE/fine.py" tower ;;      # small, and in twice the resolution (4 pictures)
    fair) "$PY" "$HERE/fine.py" fair ;;
    *) "$PY" "$HERE/pack.py" "$n" ;;
  esac
done
