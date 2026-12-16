#!/bin/zsh
# A robot plays the whole game with its own buttons, from the first step to the last word: tools/tour.sh [diary.txt]
# It follows the routes in tools/sim/routes, shops, naps, has breakfast and answers the Wake-Up Call. Two hours of play take about a minute once Unity has started. The diary says in which minute
# everything happened. Ends with an error if anything went wrong or the robot had to be helped. Works on a copy of the project, so the editor can stay open.
set -u; R=${0:A:h:h}; V=$(sed -n 's/^m_EditorVersion: //p' $R/game/ProjectSettings/ProjectVersion.txt); U=${UNITY:-/Applications/Unity/Hub/Editor/$V/Unity.app/Contents/MacOS/Unity}
C=${HILLS_COPIES:-$R/build/copies}; p=$C/Tour; mkdir -p $C; export HILLS_DIARY=${${1:-$C/diary.txt}:a} HILLS_ROUTES=$R/tools/sim/routes
if [ ! -d $p ]; then mkdir -p $p; [ -d $R/game/Library ] && cp -Rc $R/game/Library $p/Library 2>/dev/null; fi
rsync -a --delete $R/game/Assets $R/game/Packages $R/game/ProjectSettings $p/; rm -f $p/Temp/UnityLockfile $HILLS_DIARY
$U -batchmode -projectPath $p -executeMethod Hills.EditorTools.Tour.Run -logFile $C/Tour.log; rc=$?
[ -f $HILLS_DIARY ] && { head -20 $HILLS_DIARY | sed '/^$/q'; echo "diary: $HILLS_DIARY"; } || { echo "no diary, see $C/Tour.log"; tail -5 $C/Tour.log; rc=1; }; exit $rc
