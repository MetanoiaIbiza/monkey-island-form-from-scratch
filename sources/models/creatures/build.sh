#!/bin/bash
# build.sh [goat] [keeper]     makes the goat and the Keeper; the files for the game land in $WORK/packed (WORK is tmp/ next to this script unless it is set)
# PY: Python with numpy, scipy, scikit-image and Pillow.  BPY: Python with Blender's module bpy (may be the same one)
set -e
cd "$(dirname "$0")"; export WORK="${WORK:-$PWD/tmp}"; PY="${PY:-python3}"; mkdir -p "$WORK/packed"
[ $# -gt 0 ] || set -- goat keeper
for n in "$@"; do
  case $n in                       # quality of the textures: colour, normals, and for the Keeper one tile of the scales and their pattern (L = without loss)
    goat) q="0=80 1=84" ;;
    keeper) q="0=80 1=66 2=78 3=L" ;;
    *) echo "unknown: $n"; exit 1 ;;
  esac
  "$PY" "${n}_make.py"
  node enc.mjs "$WORK/$n/$n.gltf" "$WORK/packed" "$n" $q
done
