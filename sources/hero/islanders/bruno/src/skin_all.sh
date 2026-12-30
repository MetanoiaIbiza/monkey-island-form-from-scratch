#!/bin/bash
# skin_all.sh : occlusion of the skin, then the skin picture (both in one machine slot, about 3 minutes)
cd "$(dirname "$0")/.."; src/run.sh n skin_ao.py && src/run.sh f skin.py
