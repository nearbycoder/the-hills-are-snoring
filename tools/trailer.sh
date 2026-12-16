#!/bin/zsh
# Films the trailer and puts it together: tools/trailer.sh OUT. Writes OUT/trailer.mp4 (1280 x 720, for the website), OUT/trailer_1080.mp4 (as good as it gets) and OUT/trailer.webp (the picture before it starts).
# The scenes are takes of game/Assets/Editor/Film.cs, the music is the game's own, the sounds are the ones the game made while it was filmed: tools/site/trailer.py. Needs ffmpeg and a python3 ($PYTHON) with numpy, scipy and Pillow.
set -eu; R=${0:A:h:h}; [ $# -gt 0 ] || { sed -n '2,3p' $0 | cut -c3-; exit 2; }; O=${1:a}; T=$(mktemp -d); trap "rm -rf $T" EXIT; mkdir -p $O
$R/tools/film.sh --raw $T $(sed -n 's/^ *\["\(t_[a-z]*\)"\].*/\1/p' $R/game/Assets/Editor/Film.cs)
${PYTHON:-python3} $R/tools/site/trailer.py $T $O/trailer_1080.mp4 --small $O/trailer.mp4 --poster $O/trailer.webp
