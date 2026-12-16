#!/bin/zsh
# Lets a finished Mac player try itself out: tools/smoke.sh "path/to/The Hills Are Snoring.app" OUT [-fill]. It plays for half a minute, takes pictures, listens, measures, and leaves; see Smoke.cs.
# If nobody is at the computer and its screen sleeps, it plays in the dark. -fill also tries the whole screen and other resolutions.
set -u; A=${1:A}; O=${2:A}; shift 2; mkdir -p $O; rm -f $O/smoke.txt $O/*.png(N)
ioreg -n Root -d1 -a | grep -A1 CGSSessionScreenIsLocked | grep -q true && set -- "$@" -dark
open -g -n "$A" --args -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -logFile $O/player.log -smoke $O "$@"
for i in {1..150}; do sleep 1; grep -qs '^done' $O/smoke.txt && break; done; sleep 2; cat $O/smoke.txt; grep -nE "Exception|not supported|stripped|not found" $O/player.log | sort | uniq -c | head; grep -qs '^done' $O/smoke.txt || { pkill -f -- "-smoke $O"; echo "it did not finish"; exit 1; }
