#!/bin/bash
# build_all.sh [head folder]   makes everything in this folder again from the scripts: textures/, clothes.blend, accessories.blend, mats.json, hide.json
#   head folder (default heads/A) only matters for glasses, cap and hat: they are measured on that head. The clothes are built on the body alone.
#   Needs: ../heads/A (head_shape.npz, head.blend), ../poses/poses.py (clips that the jacket is fitted to), ../clothes_island (trousers = body the jacket hangs over).
#   About 2 minutes on 4 cores. ./build_all.sh acc heads/A : only the accessories. PY = Python with bpy, SLOT = optional command in front of it (for example "nice -n 10")
cd "$(dirname "$0")" || exit 1; mkdir -p tmp textures; export PYTHONDONTWRITEBYTECODE=1; F='INFO\|OBJ\|eprec\|use_nodes\|^Info\|Read blend\|empty scene'
run() { echo "== $*"; ${SLOT:-} ${PY:-/tmp/vedra/bl/venv/bin/python} "$@" 2>&1 | grep -v "$F" | tail -${TAIL:-6}; [ "${PIPESTATUS[0]}" = 0 ] || { echo "FAILED: $*"; exit 1; }; }
if [ "$1" != acc ]; then
  run gala_base.py          # body, bones and weights                       -> tmp/base_fit.npz
  run gala_poses.py         # bone matrices of all clips                    -> tmp/poses.npz
  run gala_common.py        # trousers and boots of the other folder        -> tmp/common, tmp/trousers.npz
  run gala_jacket_tex.py    # jacket: shape, folds, baked textures          -> tmp/jacket.npz, textures/jacket_*
  run gala_shirt.py         # black shirt                                   -> tmp/shirt.npz, textures/shirt_*
  run gala_metal_tex.py     # pendant, watch, rings                         -> textures/metal_*
  run gala_export.py        # weights, bind pose                            -> clothes.blend, mats.json, hide.json
else shift; fi
run make_accessories.py --head "${1:-heads/A}"      # glasses, cap, hat     -> accessories.blend, textures/acc_*, mats.json
echo "all built"
