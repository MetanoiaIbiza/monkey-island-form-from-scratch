#!/bin/bash
# builds the dog. ./make.sh : everything from nothing, 5 minutes on 4 cores.   ./make.sh from sculpt|mesh|uv|bake|weights|parts|assemble : from this step on
# "./make.sh from assemble" also works without the other steps: it takes the finished arrays from final/ and the pictures from tex/
# "./make.sh keep" puts the arrays of the last complete build into final/
# result: hero/out/dog.gltf.json + dog_*.webp (these go to game/assets), dog.blend, dog_raw/ (mesh for hero/poses/publish.sh). OUT=/somewhere/dog writes them to another place
cd "$(dirname "$0")"; mkdir -p cache tex
if [ "$1" = keep ]; then for n in mesh uv weights parts lids claw_uv nose_uv; do cp cache/$n.npz final/ || exit 1; done; echo "kept in final/"; exit; fi
steps=(joints sculpt mesh uv bake weights parts assemble); start=${2:-joints}; go=0
step() {
  case $1 in
    sculpt) ./run sculpt.py body && ./run sculpt.py head nose paws;;
    bake) ./run bake.py prep && ./run bake.py paint && ./run bake.py relief;;
    joints|uv|assemble) ./run_bl $1.py;;
    *) ./run $1.py;;
  esac; }
for s in "${steps[@]}"; do [ "$s" = "$start" ] && go=1; [ $go = 1 ] || continue; t=$SECONDS; echo "== $s"
  step $s > cache/log_$s.txt 2>&1 || { tail -20 cache/log_$s.txt; echo "FAILED: $s"; exit 1; }
  grep -v "INFO\|WARN\|^$\|Deprec\|ERROR" cache/log_$s.txt | tail -${LINES_:-3} | cut -c1-260; echo "   $((SECONDS - t)) s"; done
