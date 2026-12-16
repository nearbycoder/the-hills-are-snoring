#!/bin/zsh
# Players for every platform: tools/build.sh Web WebPhone Mac Windows Linux Android Phone Simulator (or "All").
# Every one is built from a copy of the project under build/copies, so the editor can stay open and the next build only does what has changed. They end up in build/ (or $HILLS_OUT).
set -u; R=${0:A:h:h}; [ -f $R/keys/android.env ] && source $R/keys/android.env; V=$(sed -n 's/^m_EditorVersion: //p' $R/game/ProjectSettings/ProjectVersion.txt); U=${UNITY:-/Applications/Unity/Hub/Editor/$V/Unity.app/Contents/MacOS/Unity}
export HILLS_OUT=${HILLS_OUT:-$R/build}; C=${HILLS_COPIES:-$R/build/copies}; [[ $C == *--* ]] && { echo "this beta of Unity cannot compile in a folder with -- in its path: $C"; exit 2; }; mkdir -p $HILLS_OUT $C; [ "${1:-}" = All ] && set -- Web WebPhone Mac Windows Linux Android Phone Simulator
typeset -A target=(Web WebGL WebPhone WebGL Mac StandaloneOSX Windows StandaloneWindows64 Linux StandaloneLinux64 Android Android Phone iOS Simulator iOS); bad=0
for b in "$@"; do
  t=${target[$b]:-}; [ -z "$t" ] && { echo "no such platform: $b"; exit 2; }; p=$C/$b; t0=$SECONDS
  if [ ! -d $p ]; then mkdir -p $p; [ -d $R/game/Library ] && cp -Rc $R/game/Library $p/Library 2>/dev/null; fi
  rsync -a --delete $R/game/Assets $R/game/Packages $R/game/ProjectSettings $p/; rm -f $p/Temp/UnityLockfile
  case $b in Web|WebPhone) rm -rf $p/Assets/Resources/Audio/music $p/Assets/Resources/Audio/music.meta $p/Assets/Resources/Audio/sfx $p/Assets/Resources/Audio/sfx.meta;; esac
  [ $b = WebPhone ] && sed -i '' 's/const bool Phones = false/const bool Phones = true/' $p/Assets/Editor/Setup.cs
  for try in 1 2; do nice -n ${HILLS_NICE:-0} $U -batchmode -quit -projectPath $p -buildTarget $t -executeMethod Hills.EditorTools.Build.$b -logFile $HILLS_OUT/$b.log; rc=$?; [ $rc -eq 0 ] && break; grep -q NETSDK1004 $HILLS_OUT/$b.log || break; done    # the first Linux build sometimes misses a file it only then creates
  echo "$b exit=$rc $((SECONDS-t0))s $(grep -h HILLSBUILD $HILLS_OUT/$b.log | tail -1)"; [ $rc -ne 0 ] && { bad=1; grep -nE "error CS|Error building|BuildFailed|Exception:|error:" $HILLS_OUT/$b.log | head -12; }
done; exit $bad
