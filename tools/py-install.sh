#!/usr/bin/env bash
# Installs the prebuilt quag wheel of a Quag release into a Python environment, for machines without a
# C compiler (otherwise the app's pyproject.toml git reference builds it).
#
#   tools/py-install.sh vX.Y.Z [tui] [qt]        into the active venv (or $PYTHON)
#
# The wheel works on Python 3.10+ (stable ABI). Linux x86_64 and Windows x64.
# Once per machine: tools/setup-machine.sh (access to the private repo).
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
tag=$1; shift
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "bad tag: $tag (vX.Y.Z)" >&2; exit 2; }
extras=$(IFS=,; echo "$*")
for e in "$@"; do [[ $e == tui || $e == qt ]] || { echo "unknown extra: $e (tui, qt)" >&2; exit 2; }; done

py=${PYTHON:-python}
case "$(uname -s)" in
  Linux) pattern="quag-${tag#v}-cp310-abi3-manylinux*x86_64.whl" ;;
  MINGW*|MSYS*|CYGWIN*) pattern="quag-${tag#v}-cp310-abi3-win_amd64.whl" ;;
  *) echo "no prebuilt wheel for $(uname -s): use the git reference (needs a C compiler)" >&2; exit 1 ;;
esac

dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
gh release download "$tag" -R Primitation/APP-UI -p "$pattern" -D "$dir"
wheel=$(ls "$dir"/*.whl)
"$py" -m pip install "$wheel${extras:+[$extras]}"
echo "✓ quag ${tag#v}${extras:+ [$extras]} in $("$py" -c 'import sys; print(sys.prefix)')"
