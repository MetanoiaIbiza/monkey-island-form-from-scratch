#!/bin/bash
# run.sh <script.py> args : one step of the clothes build, quiet. PY = Python with bpy, SLOT = optional command in front of it (for example "nice -n 10")
set -o pipefail; cd /tmp/vedra/hero/clothes_island; mkdir -p tmp tex; PYTHONDONTWRITEBYTECODE=1 ${SLOT:-} ${PY:-/tmp/vedra/bl/venv/bin/python} "$@" 2>&1 | { grep -vE "INFO|OBJ import" || true; }
