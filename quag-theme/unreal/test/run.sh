#!/usr/bin/env bash
# Smoke test of the Unreal plugin's C++ over the core, without Unreal: builds the plugin's QuagCore.cpp and its
# QuagColors against stand-ins for the Unreal types (test/stubs), with the C core exactly as a packed zip holds
# it, then checks the results. Usage: quag-theme/unreal/test/run.sh path/to/QuagStyle-vX.zip
# It catches type mistakes and wrong results; it is not a real Unreal build.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
zip=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
unzip -q "$zip"
mod=QuagStyle/Source/QuagStyle
mkdir gen
awk '/^namespace QuagColors$/,/^}$/' "$mod/Public/QuagStyle.h" > gen/colors_block.h
grep -q 'FromCore(QUAG_COLOR_BG)' gen/colors_block.h || { echo "QuagColors block not found"; exit 1; }
# as UBT builds the module: the .c files as C (C99 here, the oldest mode they must build in), exported
for f in "$mod"/Private/libquag/*.c; do
  "${CC:-cc}" -std=c99 -c -I"$mod/Public" -I"$mod/Private/libquag" -DQUAG_SHARED=1 -DQUAG_BUILDING=1 \
    -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror "$f" -o "$(basename "$f").o"
done
"${CXX:-c++}" -std=c++20 -Wall -Wextra -Wshadow -Wconversion -Werror -I"$here/stubs" -Igen -I"$mod/Public" \
  -DQUAG_SHARED=1 "$mod/Private/QuagCore.cpp" "$here/quag_core_test.cpp" ./*.o -lm -o quag_core_test
./quag_core_test
