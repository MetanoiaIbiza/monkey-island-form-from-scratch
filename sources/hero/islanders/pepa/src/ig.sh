#!/bin/bash
# ig.sh <name> <w> <h> <touch> <quality> <shots.json> : queues src/ingame.js in the background (pictures wip/g/<name>_*.png, log wip/ig_<name>.log). wip/serve.port holds the port of a served copy of the game with the models in it, wip/lib.path the place of the test library g_lib.js of the game
H="$(cd "$(dirname "$0")/.." && pwd)"; cd "$H"; export LIB="${LIB:-$(cat wip/lib.path)}" GAME="http://localhost:$(cat wip/serve.port)" LIMIT="${LIMIT:-1100}"
setsid nohup "$H/../../../tools/slot" node "$H/src/ingame.js" "$H/wip/g/$1_" "$2" "$3" "$4" "$5" "$H/$6" > "wip/ig_$1.log" 2>&1 &
