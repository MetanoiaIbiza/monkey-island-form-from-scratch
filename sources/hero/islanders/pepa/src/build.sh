#!/bin/bash
# build.sh [from] : builds Pepa completely from the base body to the files in out/ (about 25 minutes of computing; the steps marked "slot" wait for a free machine slot).
# from: number of the first step, so that a change only repeats what follows it. every step writes its log to wip/build.log
cd "$(dirname "${BASH_SOURCE[0]}")/.."; mkdir -p wip tex out look; F=${1:-1}; N=0; : > wip/build.log
s() { N=$((N+1)); [ $N -lt $F ] && return 0; echo "$N  $*"; echo "== $N $*" >> wip/build.log; src/run.sh "$@" >> wip/build.log 2>&1 || { echo "stopped at step $N ($*), see wip/build.log"; exit 1; }; }
s b  body.py                 # 1  body and rig from the CC0 base mesh and targets.json -> wip/base.npz, wip/rig.npz
s n  loops.py                # 2  islands and edges of the base mesh
s n  rings.py                # 3  rings of points round the eyes
s n  sculpt.py               # 4  last shaping of the face
s n  skinmesh.py             # 5  visible skin with its picture layout
s n  shapes.py               # 6  the 14 face shapes
s f  tex_eyes.py             # 7  picture of the eyes
s n  eyes_part.py 12         # 8  eyeballs, phone version
s n  eyes_part.py            # 9  eyeballs
s n  mouth.py                # 10 teeth, tongue, cavity
s n  mouth.py lo             # 11 
s f  tex_hair.py             # 12 picture of hair, brows and lashes
s n  hairs.py                # 13 hair and bun
s n  hairs.py lo             # 14 
s n  lashes.py               # 15 lashes and loose brow hairs
s n  lashes.py lo            # 16 
s n  wear.py                 # 17 clothes, hoops, ribbon, bowl and ladle as fine surfaces
s n  acts.py                 # 18 the eleven clips
s ns hide.py                 # 19 what is never seen (slot, 5 minutes)
s n  atlas.py                # 20 cloth: picture places, thinning
s n  atlas.py lo             # 21 
s ns skin_ao.py hair clothes # 22 soft shadows on the skin (slot)
s fs skin.py                 # 23 paints the skin (slot, 3 minutes)
s n  skin_part.py            # 24 skin as game mesh
s n  skin_part.py lo         # 25 
s ns tex_cloth.py            # 26 pictures of the cloth (slot, 5 minutes; needs the skin mesh)
s n  settle.py full          # 27 cloth that lies under other cloth is pressed below it in all poses; what nobody can see goes (prune.py)
s n  settle.py lo            # 28 
s n  assemble.py both        # 29 writes out/
python3 src/check.py | grep -v '^ok'      # names, order, sizes, lengths
tail -n 2 wip/build.log
