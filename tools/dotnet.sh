#!/bin/sh
# Runs the .NET SDK that ships inside Unity 7, so no separate install is needed. The solver is greedy: it runs at low priority on a few threads (HILLS_THREADS for more).
D=/Applications/Unity/Hub/Editor/7000.0.0b1/Unity.app/Contents/Resources/Scripting/DotNetSdk/dotnet
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_CLI_HOME="${TMPDIR:-/tmp}" DOTNET_PROCESSOR_COUNT="${HILLS_THREADS:-5}"
exec nice -n "${HILLS_NICE:-10}" "$D" "$@"
