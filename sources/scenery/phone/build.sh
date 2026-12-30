#!/bin/bash
# build.sh     makes the lighter versions for phones (*_m.gltf.json, *_m.webp) out of the full ones in game/assets. They land in $OUT (tmp/ next to this script unless it is set)
# The figures (player, Tomeu, Pepa, Bruno) bring their own phone models, see sources/hero
# Needs node with the packages of sources/npmtools (run "npm ci" there once) and PY = Python with Pillow. Run it again whenever one of the full files has changed
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="${OUT:-$HERE/tmp}"; PY="${PY:-python3}"; A=/tmp/vedra/game/assets; mkdir -p "$OUT"
# model, share of the triangles that stays, largest error (share of the size), -sv: points may move as well
while read -r name share err flags; do
  node /tmp/vedra/npmtools/lod.mjs "$A/$name.gltf.json" "$OUT/${name}_m.gltf.json" "$share" "$err" $flags
done <<'LIST'
tower 0.2 0.01 -sv
vedra 0.23 0.01 -sv
LIST
"$PY" "$HERE/pictures.py" "$A" "$OUT"
