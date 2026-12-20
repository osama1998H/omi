#!/bin/sh
export DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1
work=$(cd "$1" && pwd)
src=$(cd "$2" && pwd)
total=$(cat "$src"/*.cs | grep -oE '\[(Fact\]|InlineData\()' | wc -l | tr -d ' ')
project="$work/src/Tracker/Tracker.csproj"
if [ ! -f "$project" ]; then
    project=$(find "$work/src" -name '*.csproj' 2>/dev/null | head -n 1)
fi
hdir=$(mktemp -d "${TMPDIR:-/tmp}/hidden-dotnet.XXXXXX")
cat > "$hdir/Hidden.Tests.csproj" <<CSPROJ
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <IsPackable>false</IsPackable>
    <NuGetAudit>false</NuGetAudit>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.4" />
  </ItemGroup>
  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>
  <ItemGroup>
    <ProjectReference Include="$project" />
  </ItemGroup>
</Project>
CSPROJ
cp "$src"/*.cs "$hdir"/
dotnet test "$hdir/Hidden.Tests.csproj" --nologo --logger "trx;LogFileName=hidden.trx" --results-directory "$hdir/results" --blame-hang-timeout 120s >&2 2>&1
passed=0
trx="$hdir/results/hidden.trx"
if [ -f "$trx" ]; then
    found=$(grep -oE '<Counters [^>]*' "$trx" | grep -oE ' passed="[0-9]+"' | grep -oE '[0-9]+' | head -n 1)
    [ -n "$found" ] && passed=$found
fi
[ "$passed" -gt "$total" ] && passed=$total
rm -rf "$hdir"
echo "HIDDEN $passed $total"
exit 0
