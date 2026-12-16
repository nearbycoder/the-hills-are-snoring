#!/bin/zsh
# Takes the pictures and clips for the website out of the real game: tools/film.sh OUT [name ...]
# Every take of game/Assets/Editor/Film.cs starts the game anew and lets the routes of the solver act. Pictures become OUT/shot_01.webp and so on (1920 x 1080), clips OUT/run.mp4 and so on (1280 x 720, 60 pictures a second).
# tools/film.sh --raw OUT name ... leaves the single pictures as they are, for tools/trailer.sh.
# Needs ffmpeg and cwebp. Works on a copy of the project, so the editor can stay open.
set -u; R=${0:A:h:h}; V=$(sed -n 's/^m_EditorVersion: //p' $R/game/ProjectSettings/ProjectVersion.txt); U=${UNITY:-/Applications/Unity/Hub/Editor/$V/Unity.app/Contents/MacOS/Unity}
plain=0; [ "${1:-}" = --raw ] && { plain=1; shift; }; [ $# -gt 0 ] || { sed -n '2,5p' $0 | cut -c3-; exit 2; }
O=${1:a}; shift; C=${HILLS_COPIES:-$R/build/copies}; p=$C/Film; raw=$C/takes; [ $plain = 1 ] && raw=$O; mkdir -p $O $p; [ $plain = 1 ] || rm -rf $raw; export HILLS_FILM=$raw HILLS_ROUTES=$R/tools/sim/routes HILLS_TAKES="$*"
if [ ! -d $p/Library ] && [ -d $R/game/Library ]; then cp -Rc $R/game/Library $p/Library 2>/dev/null; fi
rsync -a --delete $R/game/Assets $R/game/Packages $R/game/ProjectSettings $p/; rm -f $p/Temp/UnityLockfile
$U -batchmode -projectPath $p -executeMethod Hills.EditorTools.Film.Run -logFile $C/Film.log || { grep "^TAKE" $C/Film.log; echo "see $C/Film.log"; exit 1; }
[ $plain = 1 ] && exit
for d in $raw/*(N/); do
  ffmpeg -y -v error -framerate 60 -i $d/f_%04d.jpg -vf "scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slower -crf 26 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -an $O/${d:t}.mp4 || exit 1
done
for f in $raw/*.png(N); do ffmpeg -y -v error -i $f -vf "scale=1920:1080:flags=lanczos" $raw/small.png && cwebp -quiet -q 84 -m 6 -sharp_yuv $raw/small.png -o $O/${f:t:r}.webp && rm $raw/small.png || exit 1; done
ls -l $O | awk 'NR > 1 { printf "%-16s %6.0f KB\n", $NF, $5 / 1024 }'; rm -rf $raw
