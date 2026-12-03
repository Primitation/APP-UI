#!/usr/bin/env bash
# Packs the QuagStyle Unreal plugin with the shared C core (libquag) inside it: Public/quag.h and
# Private/libquag/*.c, which UBT compiles into the module.
#
#   tools/unreal-plugin.sh [--out DIR]   → DIR/QuagStyle-v<VERSION>.zip         (no mascot: any plugin)
#                                          DIR/QuagStyle-v<VERSION>-mascot.zip  (private plugins only, DESIGN.md §6)
#                                          default DIR: dist/
#   tools/unreal-plugin.sh --in-place    → puts the core into quag-theme/unreal/QuagStyle itself (git ignores it),
#                                          to build the plugin straight from APP-UI.
#
# A project unzips one of them into its Plugins/ folder; to update, replace that folder with a newer zip.
set -euo pipefail
cd "$(dirname "$0")/.."

version=$(cat VERSION)
plugin=quag-theme/unreal/QuagStyle
core=quag-theme/core
out=dist
in_place=false
while [ $# -gt 0 ]; do
  case "$1" in
    --out) out="$2"; shift 2 ;;
    --in-place) in_place=true; shift ;;
    *) echo "usage: tools/unreal-plugin.sh [--out DIR] | --in-place" >&2; exit 2 ;;
  esac
done

put_core() {  # $1 = a QuagStyle plugin folder
  local mod="$1/Source/QuagStyle"
  cp "$core/include/quag.h" "$mod/Public/quag.h"
  rm -rf "$mod/Private/libquag"
  mkdir -p "$mod/Private/libquag"
  cp "$core"/src/*.c "$core"/src/*.h "$mod/Private/libquag/"
}

if $in_place; then
  put_core "$plugin"
  echo "✓ libquag $version copied into $plugin (ignored by git)"
  exit 0
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"
out=$(cd "$out" && pwd)

pack() {  # $1 = zip name, $2 = with mascot (true / false)
  rm -rf "$work/QuagStyle"
  cp -r "$plugin" "$work/QuagStyle"
  rm -rf "$work/QuagStyle/Source/QuagStyle/Private/libquag" "$work/QuagStyle/Source/QuagStyle/Public/quag.h" \
         "$work/QuagStyle/Binaries" "$work/QuagStyle/Intermediate"
  put_core "$work/QuagStyle"
  $2 || rm -rf "$work/QuagStyle/Resources/Mascot"
  rm -f "$out/$1"
  (cd "$work" && zip -qrX "$out/$1" QuagStyle)
  echo "✓ $out/$1"
}

pack "QuagStyle-v$version.zip" false
pack "QuagStyle-v$version-mascot.zip" true
