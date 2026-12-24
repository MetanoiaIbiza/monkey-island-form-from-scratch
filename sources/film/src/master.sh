#!/bin/bash
# the final film: src/master.sh <name> <A|B> [h=1440]   two render processes (2 threads each, never more: memory) that share the work by lock files; can be started again at any time and goes on where it stopped.
# A: pictures 0-235 (without the pair, it is first seen at 246), then helps with the pair and the loop.   B: every single picture from 236 to 313 (fast movement close by, nothing is guessed there), then every 2nd up to 599.
# In the other parts every 2nd picture is computed, the rest is made by src/post.py between(). On the chart 3 rays per pixel look the same as 5.
F=/tmp/vedra/film; cd $F; n=$1; w=$2; h=${3:-1440}; B="../bl/venv/bin/python -I src/render.py -- out=out/$n h=$h spp=5 blur=0 threads=2 order=coarse"
one(){ for k in 1 2 3 4 5 6; do   # a process that was ended by the system leaves a lock: take it away and go on
    for f in out/$n/*.lock; do [ -e "$f" ] && ! kill -0 $(cat $f) 2>/dev/null && rm -f $f; done
    $B "$@" 2>&1 | grep --line-buffered "^0[0-9]* set\|DONE\|rror\|illed"; [ ${PIPESTATUS[0]} = 0 ] && break; echo "again after an unexpected end $(date -u +%H:%M:%S)"; sleep 3; done; }
main(){
  if [ $w = A ]; then one a=0 b=120 step=2 skip=pair spp=3; echo "CHART READY $(date -u +%H:%M:%S)"; one a=120 b=236 step=2 skip=pair spp=${ASPP:-5}; echo "ROCK READY $(date -u +%H:%M:%S)"; fi
  one a=236 b=314 step=1; echo "PAIR READY $(date -u +%H:%M:%S)"; one a=314 b=600 step=2 spp=${LSPP:-5}; echo "$w READY $(ls out/$n/*.exr | wc -l) pictures $(date -u +%H:%M:%S)"
}
main; exit
