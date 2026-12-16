#!/bin/zsh
# The ways through all courses that the "?" in the game knows (game/Assets/Scripts/Game/Guide.cs). They were found by the solver and lie as button presses in tools/sim/routes:
#   r<course>_<acts>_<goosebumps>.txt      from the start tape into the hoop, for the guide and for the robot that plays the whole game (tools/tour.sh)
#   out_r<course>_<acts>.txt               from the middle of a hall into the next one, only for the robot
#
#   tools/guide.sh              runs every route on the maps of today, looks again for those that no longer arrive (some take minutes) and writes Resources/Guide/ways.txt
#   tools/guide.sh --check      only says which routes no longer arrive. Run it after every change to the movement or to a map
#   tools/guide.sh --new r07:uibr:2 ...     looks for a route, whether there is one or not
set -u; R=${0:A:h:h}; cd $R; M=game/Assets/Resources/Maps; D=tools/sim/routes; O=game/Assets/Resources/Guide; T=$(mktemp -d); trap "rm -r $T" EXIT; SIM=$R/tools/sim.sh; bad=0
find_way() { local m=$1 k=$2 r=$3; echo "looking for a way through $m with $k, goosebumps $r"; $SIM solve $M/$m.txt --kit $k --rise $r --quick --again 8 --max 60 --save $D/${m}_${k}_$r.txt | tail -1; rm -f $D/${m}_${k}_$r.txt.way; }
[ "${1:-}" = --new ] && { shift; for j in "$@"; do w=(${(s.:.)j}); find_way $w[1] $w[2] ${w[3]:-0}; done; exit; }
for f in $D/r*.txt; do
  w=(${(s:_:)${f:t:r}})      # it has to arrive wherever the three acts put the course
  if ! say=$($SIM replay $M/$w[1].txt $f --rise $w[3] --world | tail -1); then echo "$f: $say"; bad=1; [ "${1:-}" = --check ] && continue; find_way $w[1] $w[2] $w[3]; fi
  [ "${1:-}" = --check ] || $SIM replay $M/$w[1].txt $f --rise $w[3] --track $T/${f:t} > /dev/null
done
[ "${1:-}" = --check ] && { [ $bad = 0 ] && echo "all $(ls $D/r*.txt | wc -l | tr -d ' ') routes arrive"; exit $bad; }
mkdir -p $O; cat $T/r*.txt > $O/ways.txt; echo "$(wc -l < $O/ways.txt | tr -d ' ') ways, $(wc -c < $O/ways.txt | tr -d ' ') bytes"
