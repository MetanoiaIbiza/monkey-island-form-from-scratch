#!/bin/bash
# build.sh [player] [dog]   puts the two figures together out of their finished parts, packs them for the game and compares them with the files in the game. About 1 minute
#   out/hero_A.gltf.json + hero_A_0.webp ... hero_A_38.webp   the player. In the game: assets/hero.gltf.json and the pictures with the same names
#   out/dog.gltf.json + dog_0.webp ... dog_10.webp            the dog, the same names in the game
# Needs fetch.sh. PY = Python with bpy, SLOT = optional command in front of it (for example "nice -n 10"), OUT = another folder for the results
set -e; cd /tmp/vedra/hero; export PYTHONDONTWRITEBYTECODE=1; OUT="${OUT:-/tmp/vedra/hero/out}"; mkdir -p "$OUT"; PY="${PY:-/tmp/vedra/bl/venv/bin/python}"; G=/tmp/vedra/game/assets
for w in ${@:-player dog}; do
  if [ $w = player ]; then ${SLOT:-} "$PY" assemble.py --head heads/A --clothes clothes_island clothes_gala --parts clothes_gala/accessories.blend --out "$OUT/hero_A"; new="$OUT/hero_A.gltf.json"; old=$G/hero.gltf.json
  else OUT="$OUT/dog" dog/A/make.sh from assemble; new="$OUT/dog.gltf.json"; old=$G/dog.gltf.json; fi
  echo "== $w: new / in the game"; node ../npmtools/compare.mjs "$new" "$old" || echo "not the same as in the game, see above"
done
