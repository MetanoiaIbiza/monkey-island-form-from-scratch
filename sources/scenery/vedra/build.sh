#!/bin/bash
# Es Vedra and its small neighbours for the game: form, light, colours, then the eight files gx_vedra* in game/assets. About 4 minutes on 4 cores
set -e; cd "$(dirname "$0")"; PY=${PY:-python3}; mkdir -p build
$PY bake.py 1 5 final
$PY out.py build/L_final.pkl ../../../game/assets
