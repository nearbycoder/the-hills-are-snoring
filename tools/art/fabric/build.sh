#!/bin/sh
# Builds everything in this folder and delivers it to game/Assets/Resources/Art/fabric.
#   PYTHON=/path/to/python ./build.sh            needs numpy, scipy, Pillow
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3} -I"
$PY quilt.py
$PY skin.py
$PY flannel.py
$PY small.py
$PY sheet.py
