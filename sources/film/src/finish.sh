#!/bin/bash
# finishing of the final film: src/finish.sh <name> [size=1920] [processes=4] [more values for post.py]   out/<name>/*.exr -> out/<name>_f/*.png (600 pictures)
F=/tmp/vedra/film; cd $F; mkdir -p test; n=$1; z=${2:-1920}; p=${3:-4}; shift $(($#<3?$#:3)); Q="post/venv/bin/python -I src/post.py"
[ -f out/$n/base.npz ] || $Q frames=out/$n base=1 > test/$n.base.log 2>&1
for k in $(seq 0 $((p-1))); do ( for c in $(seq $k $p 23); do $Q frames=out/$n out=out/${n}_f a=$((c*25)) b=$((c*25+25)) fill=1 calm=2 size=$z ext=png "$@" >> test/$n.f$k.log 2>&1; done ) & done; wait; echo "FINISHED $(ls out/${n}_f/*.png | wc -l) pictures $(date -u +%H:%M:%S)"
