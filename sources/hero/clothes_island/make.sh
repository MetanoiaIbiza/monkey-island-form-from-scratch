#!/bin/bash
# make.sh [first step]: builds the island outfit, trousers and boots from the scripts (all of it, or from the given step on) -> clothes.blend, hide.json, mats.json. about 6 minutes. logs: tmp/log/
# drape/ holds the three simulated fabrics that are in the game; they are used as they are. SIM=1 ./make.sh simulates them again: needed after a change of trousers.py, tee.py, shirt.py or the body.
# The simulation reacts to the last digits of its input: after any small change the folds fall a little differently, and a tip of the collar can roll under. Look at the result. If the collar is wrong, change the width a little
# and go on from the shirt: SIM=1 TAKE=.131 ./make.sh shirt.py (normal is .13). To keep new fabrics, copy tmp/{trousers,tee,shirt}_hi.npz to drape/
# run "make.sh clips.py" again whenever hero/poses/poses.py has changed: weights and hems are fitted to the clips
cd "$(dirname "$0")"; mkdir -p tmp/log tex; STEPS=("clips.py" "boots.py" "trousers.py 4" "fin_trousers.py" "straps.py" "tee.py 4" "shirt.py 3" "fin_shirt.py" "fix_w.py shirt" "chain.py" "fin_tee.py" "fix_w.py tee" "fin_acc.py" "build.py"); GO=${1:+0}; GO=${GO:-1}
for s in "${STEPS[@]}"; do
  [[ -n $1 && $s == $1* ]] && GO=1; [[ $GO == 1 ]] || continue; if [[ $SIM != 1 && $s =~ ^(trousers|tee|shirt)\.py ]]; then f=${s%%.py*}_hi.npz; cp drape/$f tmp/$f; echo "== $s  finished fabric drape/$f"; continue; fi
  l="tmp/log/${s// /_}.txt"; t0=$SECONDS; ./run.sh $s > "$l"; e=$?
  if [[ $e != 0 ]] || grep -q "Traceback" "$l"; then echo "== $s FAILED ($e)"; tail -15 "$l"; exit 1; fi
  echo "== $s  $((SECONDS - t0)) s"; tail -${LINES_:-1} "$l" | cut -c1-${WIDTH:-300}
done; echo "all steps done"
