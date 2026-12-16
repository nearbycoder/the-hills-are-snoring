#!/bin/zsh
# One layer of hills from start to finish: build.sh mid [scale] [samples]
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
L=$1; SCALE=${2:-1}; SPP=${3:-160}
[[ -n "$SKIP_FIELD" ]] || $PY -I field.py $L --res ${RES:-0}
rm -f ../../../.work/art/land/cache/${L}_numb.exr ../../../.work/art/land/cache/${L}_awake.exr
blender -b --factory-startup -P hills.py -- $L --scale $SCALE --samples $SPP 2>&1 | grep -E "RENDERED|rror|Traceback|File|scene ready" || true
$PY -I finish.py $L
