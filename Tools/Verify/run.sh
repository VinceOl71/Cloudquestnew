#!/usr/bin/env bash
# Compile every game script against Unity's engine assemblies and run the
# unit tests, without opening Unity. Exit 0 means both passed.
set -euo pipefail
export DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"

# Unity 6 renamed Rigidbody2D.velocity to linearVelocity; the 2021 assemblies
# on NuGet only know the old name, so the copy uses that.
rm -rf "$here/.build/Scripts"
mkdir -p "$here/.build/Scripts"
cp -r "$root/Assets/Scripts/." "$here/.build/Scripts/"
find "$here/.build/Scripts" -name "*.meta" -delete
find "$here/.build/Scripts" -name "*.cs" -exec sed -i 's/\.linearVelocity/.velocity/g; s/\.linearDamping/.drag/g; s/\.angularDamping/.angularDrag/g' {} +

echo "== Compile check (Assets/Scripts)"
dotnet build "$here/Compile/Compile.csproj" -nologo -v quiet -clp:ErrorsOnly

echo "== Unit tests"
dotnet test "$here/Tests/Tests.csproj" -nologo -v quiet 2>&1 | grep -v VSTEST_ARTIFACTS_DIRECTORY; test "${PIPESTATUS[0]}" -eq 0
