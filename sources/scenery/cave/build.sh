#!/bin/bash
# build.sh [samples 128] [threads 3]     makes the textures of the cave: four patterns and the light picture. They land in $OUT (tmp/ next to this script unless it is set)
# The light picture belongs to one exact shape: make it again whenever caveShape() or LIGHTS in game/gfx/cave.js has changed, and give it a new name in LIGHT_PICTURE there.
# Needs gcc, node 22.15 or newer, and PY = Python with numpy and Pillow
set -eo pipefail
cd "$(dirname "$0")"; OUT="${OUT:-$PWD/tmp}"; PY="${PY:-python3}"; mkdir -p "$OUT"
"$PY" detail.py "$OUT/gx_cave_rock.webp"
"$PY" net.py "$OUT/gx_cave_net.webp"
"$PY" door.py "$OUT/gx_cave_door.webp"
"$PY" slabs.py "$OUT/gx_cave_slabs.webp"

# light: shape of the cave out of the game's own code -> light in every corner -> picture
CAVE=/tmp/vedra/game/gfx/cave.js; NAME=$(sed -n "s/^const LIGHT_PICTURE = '\([^']*\)'.*/\1/p" $CAVE); [ -n "$NAME" ]
THREE="${THREE:-$OUT/three.module.js}"      # the 3D library of the game, three.js 0.170.0 (MIT)
[ -f "$THREE" ] || { curl -fsSL https://registry.npmjs.org/three/-/three-0.170.0.tgz | tar xzO package/build/three.module.js > "$THREE.part"; mv "$THREE.part" "$THREE"; }
[ "$OUT/trace" -nt trace.c ] || gcc -O3 -march=native -ffast-math -o "$OUT/trace" trace.c -lm -lpthread
node shape.mjs "$THREE" "$OUT/shape.bin"
"$OUT/trace" "$OUT/shape.bin" "$OUT/light.bin" "${1:-128}" "${2:-3}"
"$PY" pack.py "$OUT/shape.bin" "$OUT/light.bin" "$OUT/$NAME"
