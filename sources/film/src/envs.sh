#!/bin/bash
# makes the three Python environments of the film (about 2 GB; needs uv, https://docs.astral.sh/uv/): src/envs.sh.  Environments that exist are kept, only missing packages are added
set -e; D=/tmp/vedra; mk(){ [ -x "$1/bin/python" ] || uv venv --python "$2" "$1"; uv pip install --python "$1/bin/python" "${@:3}"; }
# Blender as a Python module (GPL 3): everything that renders
mk $D/bl/venv 3.13 bpy==5.3.1 numpy==2.5.5 pillow==13.0.0
# finishing of the pictures and encoding
mk $D/film/post/venv 3.13 numpy==2.5.5 scipy==1.18.1 opencv-python-headless==5.1.0.95 openexr==3.5.5 opencolorio==2.6.0 pillow==13.0.0
# preparation of the parts: numpy tools, fonts, cloth simulation; soundfile is for the music
mk $D/fit/venv 3.12 numpy==2.5.5 scipy==1.18.1 opencv-python-headless==5.1.0.95 pillow==13.0.0 matplotlib==3.11.2 contourpy==1.4.0 fonttools==4.69.1 brotli==1.2.1 shapely==2.2.0 numba==0.68.1 soundfile==0.14.0
