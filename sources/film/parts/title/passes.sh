#!/bin/bash
# all light passes at full size: parts/title/passes.sh "en big" "en small" "es small"   (the large letters are the same in both languages; 32 rays per pixel, the small line 20). The two lights from the left come from leftlight.py
cd /tmp/vedra/film; parts=("$@")
for l in ${LI:-key,sun,front,top,sky}; do for p in "${parts[@]}"; do read -r la pa <<< "$p"; n=32; [ "$pa" = small ] && n=20
  LIMIT=${LIMIT:-1500} src/r -s parts/title/render3d.py lang=$la part=$pa light=$l spp=${SPP:-$n} w=${W:-1400} tag=${TAG:-}; done; done; echo ALLDONE
