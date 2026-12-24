#!/bin/bash
# fetch.sh [clothes] [dog]   gets what the two figures need and what is not kept in this repository. Can be called again, what is there stays.
#   fetch.sh            Blender as a Python module, MPFB and the packers. That is enough for build.sh (1.2 GB on the disk)
#   fetch.sh clothes    also the packages for making the clothes and the small pictures of the head again, into pylib/ (0.5 GB)
#   fetch.sh dog        also the packages for sculpting the dog again, into dog/A/site/ (0.3 GB)
# Needs uv (https://docs.astral.sh/uv/), curl and Node.js 22.15 or newer
set -e; cd "$(dirname "$0")"; PY=../bl/venv/bin/python
# Blender 5.3.1 as a Python module, GPL-3.0, https://pypi.org/project/bpy/ (the film uses the same folder)
[ -x $PY ] || uv venv --python 3.13 ../bl/venv
uv pip install --python $PY bpy==5.3.1 numpy==2.5.5 pillow==13.0.0
# MPFB 2.0.18, the MakeHuman plugin for Blender: code GPL-3.0, body, bones and shapes CC0. State of 20 December 2026
C=30c159e4632ce72a6c0c6ec9650987cf432608cc; SUM=1b671629a53d7c5bce91480f9d1828ca8542c9c945a4001c0674508a079c3e19
if [ ! -d ext/mpfb2/src/mpfb ]; then
  mkdir -p ext/new; curl -fL --retry 3 https://github.com/makehumancommunity/mpfb2/archive/$C.tar.gz | tar -xz -C ext/new --strip-components=1
  got=$(cd ext/new/src/mpfb && find . -type f | LC_ALL=C sort | xargs -d '\n' sha256sum | sha256sum | cut -d ' ' -f 1)
  [ "$got" = $SUM ] || { echo "MPFB is not the expected version, see ext/new"; exit 1; }
  mv ext/new ext/mpfb2
fi
# gltfpack, glTF Transform, meshoptimizer (MIT), sharp (Apache-2.0)
(cd ../npmtools && npm ci)
for a in "$@"; do case $a in
  clothes) uv pip install --python $PY --target pylib -r requirements.txt;;
  dog) uv pip install --python $PY --target dog/A/site -r dog/A/requirements.txt;;
  *) echo "unknown: $a"; exit 1;;
esac; done
echo "everything is there"
