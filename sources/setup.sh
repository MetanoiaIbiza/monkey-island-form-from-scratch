#!/bin/bash
# Run once after cloning, before using anything in this folder: sources/setup.sh
# The scripts here use the fixed path /tmp/vedra. This makes it point to this folder, wherever the repository is.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
if [ -e /tmp/vedra ] && [ ! -L /tmp/vedra ]; then echo "/tmp/vedra exists and is not a link, please move it away first"; exit 1; fi
ln -sfn "$here" /tmp/vedra
ln -sfn ../game "$here/game"
echo "/tmp/vedra -> $here"
echo "/tmp/vedra/game -> $(cd "$here/game" && pwd -P)"
