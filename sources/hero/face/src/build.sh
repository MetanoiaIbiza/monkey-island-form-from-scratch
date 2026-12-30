#!/bin/bash
# build.sh   gives the player a living face: 14 face shapes, the inside of the mouth, eyes that turn, ten clips for conversations, a calmer idle and three short rests; then makes the lighter model for phones. About 5 minutes
#   ../out/hero.gltf.json, ../out/hero_m.gltf.json, ../out/hero_A_39.webp (picture of the eyeballs) -> game/assets
# IN = the player without all this: hero_A.gltf.json of sources/hero/build.sh, copied to game/assets/hero.gltf.json, after poses/moves/pack.mjs
# Needs sources/setup.sh and "sources/hero/fetch.sh clothes". PY = Python with bpy, numpy, scipy and pillow, SLOT = optional command in front of the long steps (for example "nice -n 10")
# What takes long is kept in ../wip and not made again: delete that folder to start from nothing. "build.sh clips" makes the clips again, after a change in clips.py or still.py
set -e; cd "$(dirname "$0")"; W=../wip; O=../out; mkdir -p $W $O; PY="${PY:-/tmp/vedra/bl/venv/bin/python}"; export IN="${IN:-/tmp/vedra/game/assets/hero.gltf.json}" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="${PYTHONPATH:-/tmp/vedra/hero/pylib}"
if grep -q hero_teeth "$IN"; then echo "$IN has the face already. Make the player with sources/hero/build.sh and poses/moves/pack.mjs first, or set IN to an older file"; exit 1; fi
say() { echo "== $*"; }
say the player as numbers; [ -f $W/game/parts.json ] || node unpack.mjs "$IN" $W/game; [ -f $W/base.npz ] || ${SLOT:-} "${BPY:-$PY}" base.py
say eyes, face, mouth; "$PY" eyes.py; "$PY" face.py
if [ "$1" = clips ] || [ ! -f $W/clips.json ]; then say clips; node pack.mjs "$IN" $W/hero.gltf.json $W/face.json; node unpack.mjs $W/hero.gltf.json $W/new; ${SLOT:-} "$PY" clips.py; fi
node pack.mjs "$IN" $W/hero.gltf.json $W/face.json $W/clips.json; node check.mjs "$IN" $W/hero.gltf.json; node unpack.mjs $W/hero.gltf.json $W/new
say phone model; [ -f $W/seen.npz ] || ${SLOT:-} "$PY" seen.py
"$PY" face.py 1; "$PY" phone.py; node pack.mjs "$IN" $W/hero_m.gltf.json $W/phone.json $W/clips_m.json; node unpack.mjs $W/hero_m.gltf.json $W/new_m; "$PY" same.py
cp $W/hero.gltf.json $W/hero_m.gltf.json $O/; ls -l $O
node demands.mjs $O/hero.gltf.json $O/hero_m.gltf.json
