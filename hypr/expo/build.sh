#!/usr/bin/env bash
# Compile hyprexpo (vue d'ensemble des espaces) pour la version de Hyprland installée.
# Module externe : https://github.com/sandwichfarm/hyprexpo (licence BSD-3), fixé sur une
# version précise. À relancer après une mise à jour de Hyprland.
set -euo pipefail

declare -A PINS=(   # version de Hyprland → commit de hyprexpo vérifié
    [0.57.2]=f538f62e17c167eeb2a513998c9c92a648ea30dc
)
OUT="$HOME/.local/state/rice/bin"
version="$(hyprctl version -j | jq -r .tag | sed 's/^v//')"
commit="${PINS[$version]:-}"
[ -n "$commit" ] || { echo "Pas de version de hyprexpo vérifiée pour Hyprland $version : ajoute-la dans $0"; exit 1; }

src="$(mktemp -d)"; trap 'rm -rf "$src"' EXIT
git -C "$src" init -q
git -C "$src" fetch -q --depth 1 https://github.com/sandwichfarm/hyprexpo "$commit"
git -C "$src" checkout -q FETCH_HEAD
echo "→ Compilation (une à deux minutes)…"
make -C "$src" -j"$(nproc)" all >/dev/null
mkdir -p "$OUT"
install -m 644 "$src/hyprexpo.so" "$OUT/hyprexpo.so"
echo "$version" > "$OUT/hyprexpo.version"     # hyprland.lua ne le charge que si ça correspond
echo "C'est prêt. Double-tape SUPER pour voir tes 9 espaces."
hyprctl reload >/dev/null
