#!/bin/bash
# build.sh <folder>: grows the wild plants and packs them, about two minutes. The three pictures land in <folder> (tmp/ next to this script if it is left out)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; TO="${1:-$HERE/tmp}"; mkdir -p "$TO"
node "$HERE/run.js"; "${PY:-python3}" "$HERE/pack.py" "$TO" "$TO/look.jpg"; rm -r "$HERE/out"
