#!/usr/bin/env bash
# Sets ONE version everywhere: VERSION, the C core, the Rust crate, the npm package, the Unreal plugin
# (and the Python package once it exists), and opens its CHANGELOG section. CI fails if any disagree.
#
#   tools/bump.sh 0.3.0
set -euo pipefail
v=${1:?usage: tools/bump.sh X.Y.Z}
[[ $v =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "bad version: $v (X.Y.Z)" >&2; exit 1; }
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

echo "$v" > VERSION
sed -i -E "s/^#define QUAG_VERSION \"[^\"]*\"/#define QUAG_VERSION \"$v\"/" quag-theme/core/include/quag.h
sed -i -E "0,/^version = \"[^\"]*\"/s//version = \"$v\"/" quag-theme/Cargo.toml
(cd quag-theme/solid && npm version "$v" --no-git-tag-version --allow-same-version >/dev/null)
sed -i -E "s/\"VersionName\": \"[^\"]*\"/\"VersionName\": \"$v\"/" quag-theme/unreal/QuagStyle/QuagStyle.uplugin
[ -f quag-theme/python/pyproject.toml ] && sed -i -E "0,/^version = \"[^\"]*\"/s//version = \"$v\"/" quag-theme/python/pyproject.toml
(cd quag-theme && cargo update -q -p quag-theme 2>/dev/null || true)

if ! grep -q "^## $v" CHANGELOG.md; then
  python3 -I - "$v" <<'PY'
import sys
v = sys.argv[1]
s = open("CHANGELOG.md").read()
head, sep, rest = s.partition("\n## ")
open("CHANGELOG.md", "w").write(f"{head}\n## {v}\n\n- \n{sep}{rest}" if sep else f"{s.rstrip()}\n\n## {v}\n\n- \n")
PY
fi
echo "✓ Quag $v: VERSION, quag.h, Cargo.toml, package.json, QuagStyle.uplugin$([ -f quag-theme/python/pyproject.toml ] && echo ', pyproject.toml'). Write its CHANGELOG lines."
