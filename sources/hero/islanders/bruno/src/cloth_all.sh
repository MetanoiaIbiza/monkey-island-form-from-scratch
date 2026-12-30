#!/bin/bash
# cloth_all.sh : shade and painting of the clothes, about 4 minutes on a busy machine: tools/slot src/cloth_all.sh > wip/tex_cloth.log
cd "$(dirname "${BASH_SOURCE[0]}")/.."; [ "$1" = paint ] || src/run.sh n cloth_ao.py; src/run.sh n tex_cloth.py
