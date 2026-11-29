#!/usr/bin/env bash
# Copy the Quag library INTO an app, so the app owns it: no path to APP-UI is needed to build the app.
#
#   tools/copy-quag.sh desktop <app-dir> [--private] [--force]   → <app-dir>/src/quag/   (quag-solid + quag.css)
#   tools/copy-quag.sh tui     <app-dir> [--private] [--force]   → <app-dir>/quag-theme/ (the Rust crate)
#
# --private  also copies the Quagsire mascot (private / personal apps only, DESIGN.md §6).
# --force    replaces an existing copy. The copy belongs to the app and may have been edited:
#            commit the app first, then review the diff.
set -euo pipefail

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
[ $# -ge 2 ] || usage
kind=$1 app=$2; shift 2
private=0 force=0
for a in "$@"; do
  case $a in
    --private) private=1 ;;
    --force) force=1 ;;
    *) echo "unknown option: $a" >&2; usage ;;
  esac
done

root="$(cd "$(dirname "$0")/.." && pwd)"
lib="$root/quag-theme"
[ -d "$app" ] || { echo "no app folder: $app" >&2; exit 1; }

case $kind in
  desktop) dest="$app/src/quag" ;;
  tui) dest="$app/quag-theme" ;;
  *) usage ;;
esac

if [ -e "$dest" ] && [ $force = 0 ]; then
  echo "$dest already exists (the app's own copy, maybe edited). Use --force to replace it." >&2
  exit 1
fi

rev="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo unknown)"
[ -z "$(git -C "$root" status --porcelain 2>/dev/null)" ] || rev="$rev + uncommitted changes"

rm -rf "$dest"
mkdir -p "$dest"
case $kind in
  desktop)
    cp -r "$lib/solid/src/." "$dest/"
    cp "$lib/web/quag.css" "$dest/quag.css"
    [ $private = 1 ] && cp "$lib/web/quagsire.gif" "$lib/web/quagsire-still.png" "$dest/"
    ;;
  tui)
    cp "$lib/Cargo.toml" "$dest/"
    cp -r "$lib/src" "$dest/src"
    if [ $private = 1 ]; then mkdir -p "$dest/assets" && cp "$lib/assets/quagsire.gif" "$dest/assets/"; fi
    ;;
esac

cat > "$dest/QUAG-COPY.md" <<MD
# Quag: this app's copy

Copied from APP-UI (\`Primitation/APP-UI\`, $rev) on $(date +%F), $kind stack, $([ $private = 1 ] && echo "private (with mascot)" || echo "public (no mascot)").

This folder belongs to the app: it builds without APP-UI, and you may edit it here.
- A fix or a new part that every app should have goes back into APP-UI by hand, in both stacks
  (Rust + Solid), then \`cargo test --all-targets\` and \`npm test\` there.
- To take a newer APP-UI: commit the app, run \`tools/copy-quag.sh $kind <app> --force\` from APP-UI,
  and review the diff (your local edits show up as removals).
MD

echo "✓ Quag copied into $dest ($rev)"
