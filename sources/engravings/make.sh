#!/bin/bash
# make.sh look <name> ... : a fast grey look at a scene -> test/pv_<name>.jpg          make.sh <name> ... : engraves the plate and writes the files of the game (1400, 900, the moments and the outlines) to out, about 5 minutes on four free cores
# GAME_ASSETS = folder "assets" of the game, NPMTOOLS = folder with node_modules (@gltf-transform/core, /extensions, /functions, meshoptimizer), PY = a python with numpy, scipy, pillow and scikit-image. gcc is needed as well
cd "$(dirname "$0")" || exit 1; : "${GAME_ASSETS:?say where the folder assets of the game is}"; export GAME_ASSETS PLATE_WIP=${PLATE_WIP:-$PWD/wip} PLATE_TEST=${PLATE_TEST:-$PWD/test} PLATE_OUT=${PLATE_OUT:-$PWD/out} OMP_NUM_THREADS=${OMP_NUM_THREADS:-4} PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}; mkdir -p "$PLATE_WIP" "$PLATE_TEST" "$PLATE_OUT"
for m in goat tower rocks vedra finds tomeu; do [ -f "$PLATE_WIP/m_$m.json" ] || node unpack.mjs "$GAME_ASSETS/$m.gltf.json" "$PLATE_WIP/m_$m.json" || exit 1; done
if [ "$1" = look ]; then shift; for n in "$@"; do $PY plate_$n.py; done; exit; fi
for n in "$@"; do PLATE_W=1400 PLATE_D=1.12 $PY plate_$n.py proof && PLATE_W=1400 $PY finish.py $n && PLATE_W=900 PLATE_D=.95 $PY plate_$n.py proof && PLATE_W=900 $PY finish.py $n; done
