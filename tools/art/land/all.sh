#!/bin/zsh
# Everything from nothing: all.sh [scale=1] [samples=160]
# PYTHON has to be a Python 3 with numpy, scipy and Pillow.
set -e
cd "$(dirname "$0")"
export PYTHON=${PYTHON:-python3}
SCALE=${1:-1}; SPP=${2:-160}
for layer in mid near far; do ./build.sh $layer $SCALE $SPP; done
for script in clock sheep single clouds; do
  blender -b --factory-startup -P $script.py -- --scale $SCALE --samples $SPP 2>&1 | grep -E "RENDERED|rror|Traceback" || true
done
# sprites.py delivers whatever the scale: only for full-size renders
[[ $SCALE == 1 ]] || exit 0
$PYTHON -I sprites.py clock_{moon,bells,hour,minute} sheep_{stand,jump,sleep} tree_{a,b,c} cottage hedge cloud_{a,b,c,d}
command -v oxipng > /dev/null && oxipng -q -o 2 --strip safe ../../../.work/art/full/land/*.png  # never with -a: the colour under the transparent edges is wanted
$PYTHON -I sheet.py
