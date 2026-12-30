#!/bin/bash
# REPO=<folder of the game repository> gjob.sh log command... : one look into the own game copy (served at GAME, usually port 8431), waits for a free machine slot
D=$(cd "$(dirname "$0")/.." && pwd); S=$(cd "$D/../../.." && pwd); L=$1; shift; cd "${REPO:?folder of the game repository}/tests" || exit 1; export GAME=${GAME:-http://localhost:8431} LIMIT=${LIMIT:-900}; exec $S/tools/slot timeout $((LIMIT+40)) "$@" > "$L" 2>&1
