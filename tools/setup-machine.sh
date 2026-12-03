#!/usr/bin/env bash
# Once per machine: lets cargo, npm and pip fetch Quag from the private GitHub repo and its packages.
# It changes YOUR settings (~/.npmrc, ~/.cargo/config.toml, git's credential helper), so run it yourself:
#
#   tools/setup-machine.sh
set -euo pipefail
command -v gh >/dev/null || { echo "install the GitHub CLI first: sudo dnf install gh" >&2; exit 1; }

# 1. the token may read packages (asks in the browser once)
if ! gh auth status 2>&1 | grep -q "read:packages"; then
  gh auth refresh -h github.com -s read:packages
fi
# 2. git (cargo and pip fetch through it) uses gh's login for github.com
gh auth setup-git
# 3. cargo fetches git dependencies with the git command (so it uses that login)
mkdir -p ~/.cargo
if ! grep -q "git-fetch-with-cli" ~/.cargo/config.toml 2>/dev/null; then
  printf '\n[net]\ngit-fetch-with-cli = true\n' >> ~/.cargo/config.toml
fi
# 4. npm: @primitation packages come from GitHub Packages, with the gh token
touch ~/.npmrc
sed -i '/^@primitation:registry=/d; /^\/\/npm.pkg.github.com\/:_authToken=/d' ~/.npmrc
{
  echo "@primitation:registry=https://npm.pkg.github.com"
  echo "//npm.pkg.github.com/:_authToken=$(gh auth token)"
} >> ~/.npmrc
chmod 600 ~/.npmrc
echo "✓ cargo, npm and pip can fetch Quag on this machine."
