#!/usr/bin/env bash
# Start a new app from a template. It depends on a released Quag (a version number, no copy of the library).
#
#   tools/new-app.sh desktop <new-folder> [--private] [--version X.Y.Z]   Solid (+ Tauri later)
#   tools/new-app.sh tui     <new-folder> [--private] [--version X.Y.Z]   Rust / ratatui
#   tools/new-app.sh py-tui  <new-folder> [--version X.Y.Z]               Python / Textual
#   tools/new-app.sh py-qt   <new-folder> [--version X.Y.Z]               Python / Qt (PySide6)
#
# --private   personal app: the Quagsire mascot is switched on (DESIGN.md §6; not in Python yet).
# --version   the Quag release to pin (default: the newest vX.Y.Z tag of APP-UI).
# Once per machine: tools/setup-machine.sh (access to the private repo and its packages).
set -euo pipefail

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
[ $# -ge 2 ] || usage
kind=$1 dest=$2; shift 2
private=0 version=""
while [ $# -gt 0 ]; do
  case $1 in
    --private) private=1 ;;
    --version) version=${2:?--version needs X.Y.Z}; shift ;;
    *) echo "unknown option: $1" >&2; usage ;;
  esac
  shift
done

root="$(cd "$(dirname "$0")/.." && pwd)"
case $kind in desktop) tpl=desktop-app ;; tui) tpl=tui-app ;; py-tui) tpl=py-tui-app ;; py-qt) tpl=py-qt-app ;; *) usage ;; esac
[ ! -e "$dest" ] || { echo "$dest already exists" >&2; exit 1; }
if [ -z "$version" ]; then
  git -C "$root" fetch -q --tags 2>/dev/null || true
  version=$(git -C "$root" tag --list 'v[0-9]*' --sort=-v:refname | head -1 | sed 's/^v//')
  [ -n "$version" ] || { echo "no Quag release yet (no vX.Y.Z tag): release one, or pass --version" >&2; exit 1; }
fi
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "bad version: $version" >&2; exit 1; }

mkdir -p "$dest"
# the template, without build output or lock files (they name the local library)
tar -C "$root/templates/$tpl" --exclude=node_modules --exclude=dist --exclude=target --exclude=.venv \
  --exclude=__pycache__ --exclude='*.egg-info' --exclude=build \
  --exclude=package-lock.json --exclude=Cargo.lock --exclude=uv.lock -cf - . | tar -C "$dest" -xf -

repo="https://github.com/Primitation/APP-UI"
case $kind in
  desktop)
    sed -i "s|\"@primitation/quag-solid\": \"file:[^\"]*\"|\"@primitation/quag-solid\": \"$version\"|" "$dest/package.json"
    grep -q "\"@primitation/quag-solid\": \"$version\"" "$dest/package.json" || { echo "could not pin quag-solid" >&2; exit 1; }
    ;;
  tui)
    features=""
    [ $private = 1 ] && features=', features = ["mascot"]'
    python3 -I - "$dest/Cargo.toml" "$repo" "$version" "$features" <<'PY'
import re, sys
path, repo, version, features = sys.argv[1:]
s = open(path).read()
s, n = re.subn(r'(?m)^# Inside APP-UI.*\n(?:#.*\n)*quag-theme = \{ path = "[^"]*" \}\n',
               f'quag-theme = {{ git = "{repo}", tag = "v{version}"{features} }}\n', s)
if n != 1: sys.exit("could not pin quag-theme in Cargo.toml")
open(path, "w").write(s)
PY
    ;;
  py-tui|py-qt)
    # a git reference pip and uv both understand; the C core compiles while installing (tools/py-install.sh
    # puts in the prebuilt wheel instead, on a machine without a C compiler)
    python3 -I - "$dest/pyproject.toml" "$repo" "$version" <<'PY'
import re, sys
path, repo, version = sys.argv[1:]
s = open(path).read()
s, n = re.subn(r'(?m)^    # Inside APP-UI.*\n    "quag\[(\w+)\]",\n',
               lambda m: f'    "quag[{m.group(1)}] @ git+{repo}@v{version}#subdirectory=quag-theme/python",\n', s)
s, k = re.subn(r'(?m)^\[tool\.uv\.sources\]\nquag = .*\n\n', '', s)
if n != 1 or k != 1: sys.exit("could not pin quag in pyproject.toml")
open(path, "w").write(s)
PY
    ;;
esac

mascot=""
if [ $private = 1 ]; then
  case $kind in py-*) mascot=" (private: no mascot in Python yet)" ;; *) mascot=" (private: mascot on)" ;; esac
fi
echo "✓ New $kind app in $dest, on Quag $version$mascot."
echo "  Next: rename it (package name, the app name in the header), then"
case $kind in
  desktop)
    [ $private = 1 ] && echo "  mascot: import mascot from \"@primitation/quag-solid/quagsire.gif\"; <EmptyState mascot={mascot} …/>"
    echo "  cd $dest && npm install && npm run dev" ;;
  tui) echo "  cd $dest && cargo run" ;;
  py-*) echo "  cd $dest && uv run my-tool        (tests: uv run pytest)" ;;
esac
