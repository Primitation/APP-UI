#!/usr/bin/env bash
# Start a new app from a template, with its own copy of the Quag library inside it.
#
#   tools/new-app.sh desktop <new-folder> [--private]    Solid (+ Tauri later), copy in src/quag/
#   tools/new-app.sh tui     <new-folder> [--private]    Rust / ratatui, copy in quag-theme/
#
# --private  personal app: the Quagsire mascot is copied and switched on (DESIGN.md §6).
set -euo pipefail

usage() { sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
[ $# -ge 2 ] || usage
kind=$1 dest=$2; shift 2
private=0
for a in "$@"; do case $a in --private) private=1 ;; *) echo "unknown option: $a" >&2; usage ;; esac; done

root="$(cd "$(dirname "$0")/.." && pwd)"
case $kind in desktop) tpl=desktop-app ;; tui) tpl=tui-app ;; *) usage ;; esac
[ ! -e "$dest" ] || { echo "$dest already exists" >&2; exit 1; }

mkdir -p "$dest"
tar -C "$root/templates/$tpl" --exclude=node_modules --exclude=dist --exclude=target -cf - . | tar -C "$dest" -xf -

flags=()
[ $private = 1 ] && flags+=(--private)
"$root/tools/copy-quag.sh" "$kind" "$dest" "${flags[@]}"

if [ $kind = tui ] && [ $private = 1 ]; then
  sed -i 's|^quag-theme = { path = "quag-theme" }.*|quag-theme = { path = "quag-theme", features = ["mascot"] }|' "$dest/Cargo.toml"
fi

echo "✓ New $kind app in $dest. Next: rename it (package name, the app name in AppHeader), then"
[ $kind = desktop ] && echo "  cd $dest && npm install && npm run dev" || echo "  cd $dest && cargo run"
