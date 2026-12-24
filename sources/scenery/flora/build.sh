#!/bin/bash
# build.sh     paints the leaves and the bark of the plants: gx_flora_leaves.webp, and leaves_look.png to look at them. They land in $OUT (tmp/ next to this script unless it is set)
# PY = Python with numpy and Pillow
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="${OUT:-$HERE/tmp}"; mkdir -p "$OUT"
"${PY:-python3}" "$HERE/leaves.py" "$OUT/gx_flora_leaves.webp" "$OUT/leaves_look.png"
