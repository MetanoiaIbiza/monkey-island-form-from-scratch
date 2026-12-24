#!/bin/bash
# publish.sh [dog mesh]   fits the movements to the finished figures. Run it again when the boots, the body, the dog or hero/dog/clips.py have changed. About 1 minute
#   1. rig of the player and a mesh with only the hands -> work/rig.blend, work/hands.blend   2. height of the soles -> sole.json   3. contact point of the palm -> palm.json
#   4. surface of the dog under the stroking hand -> stroke.json   5. fingers of that hand, bent until they touch the coat -> stroke.json   6. distance between hand and coat (only shown)
#   7. ball in the hand and its release -> throw.json   8. check of feet, knees, hips, reach and loops: has to end with GATE OK
# dog mesh = gltf or blend with the skinned dog on its rig of 28 bones; default: hero/out/dog_raw/dog.gltf, made by hero/build.sh dog
# The five JSON files kept here are the ones the player in the game was made with. publish.sh gives the same again, except stroke.json: the kept one was fitted to the dog one step before its final state.
# Both lie on the coat equally well, but in the clips pet, pet_in and pet_out the fingers differ by up to 27 degrees.
# stage.json (place of the dog beside the player) is written by hand. PY = Python with bpy, SLOT = optional command in front of it (for example "nice -n 10")
set -e -o pipefail; export PYTHONDONTWRITEBYTECODE=1
P=/tmp/vedra/hero/poses; W=$P/work; C=/tmp/vedra/hero/dog; MESH=${1:-/tmp/vedra/hero/out/dog_raw/dog.gltf}; run() { ${SLOT:-} ${PY:-/tmp/vedra/bl/venv/bin/python} "$@" 2>&1; }
[ -f "$MESH" ] || { echo "no dog mesh: run hero/build.sh dog first"; exit 1; }
run $W/cache_rig.py | grep "hands\|body z\|rror"
run $W/sole.py $P/sole.json | grep "SOLE\|rror"
run $W/palm.py | grep "contact\|rror"
run $C/clips_work/surf.py $C/clips.py "$MESH" $P/stroke.json | grep "^meshes\|rror"
run $W/fit_hand.py $P/poses.py $C/clips.py "$MESH" $P/stage.json $P/stroke.json | grep "fingers fitted\|rror"
run $W/touch.py $P/poses.py $C/clips.py "$MESH" $P/stage.json | grep -v "INFO\|Draco\|MeshOpt" | tail -25
run $W/ball.py | grep "throw.json\|rror"
run $C/clips_work/publish_test.py $C/clips.py | grep "PUBLISH TEST OK\|rror"
run $W/check_man.py $P/poses.py | grep "==\|GATE\|rror"
