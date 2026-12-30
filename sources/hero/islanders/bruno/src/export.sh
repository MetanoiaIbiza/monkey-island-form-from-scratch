#!/bin/bash
# export.sh : packs both versions of the figure from the finished parts into out/
cd "$(dirname "$0")/.."; P=head,body,eyes,teeth,hair,face,clothes,palette,brush
src/run.sh n gltf.py bruno $P fps=24 nn=8 vp=14 && src/run.sh n gltf.py bruno_m $P fps=15 suf=_m nn=8 vp=13 && python3 src/check.py
