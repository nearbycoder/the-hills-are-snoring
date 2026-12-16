#!/bin/sh
# Build (only when something changed) and run the simulation tools: feel report, course solver, economy simulator.
R="$(cd "$(dirname "$0")/.." && pwd)"; W="$R/.work"; D="$W/simbin/sim.dll"; mkdir -p "$W"
if [ ! -f "$D" ] || [ -n "$(find "$R/tools/sim" "$R/game/Assets/Scripts/Core" -name '*.cs*' -newer "$D" -not -name '*.gen.csproj' -not -name '*.meta' 2>/dev/null | head -1)" ]; then
  i=0; while ! mkdir "$W/sim.lock" 2>/dev/null; do i=$((i+1)); [ $i -gt 120 ] && break; sleep .5; done
  "$R/tools/dotnet.sh" build "$R/tools/sim" -c Release -v q -o "$W/simbin" --property:BaseIntermediateOutputPath="$W/simobj/" 2>&1 | grep -E "error|warning CS" && { rmdir "$W/sim.lock"; exit 1; }
  touch "$D"; rmdir "$W/sim.lock" 2>/dev/null
fi
exec "$R/tools/dotnet.sh" "$D" "$@"
