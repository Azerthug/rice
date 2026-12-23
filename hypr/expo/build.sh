#!/usr/bin/env bash
# Builds hyprexpo (workspace overview) for the installed Hyprland version.
# External plugin: https://github.com/sandwichfarm/hyprexpo (BSD-3 licence), pinned to an
# exact version. Run again after a Hyprland update.
set -euo pipefail

declare -A PINS=(   # Hyprland version → checked hyprexpo commit
    [0.57.2]=f538f62e17c167eeb2a513998c9c92a648ea30dc
)
OUT="$HOME/.local/state/rice/bin"
version="$(hyprctl version -j | jq -r .tag | sed 's/^v//')"
commit="${PINS[$version]:-}"
[ -n "$commit" ] || { echo "No checked hyprexpo version for Hyprland $version: add it in $0"; exit 1; }

src="$(mktemp -d)"; trap 'rm -rf "$src"' EXIT
git -C "$src" init -q
git -C "$src" fetch -q --depth 1 https://github.com/sandwichfarm/hyprexpo "$commit"
git -C "$src" checkout -q FETCH_HEAD
echo "→ Building (one to two minutes)…"
make -C "$src" -j"$(nproc)" all >/dev/null
mkdir -p "$OUT"
install -m 644 "$src/hyprexpo.so" "$OUT/hyprexpo.so"
echo "$version" > "$OUT/hyprexpo.version"     # hyprland.lua only loads it if this matches
echo "Ready. Double-tap SUPER to see your 9 workspaces."
hyprctl reload >/dev/null
