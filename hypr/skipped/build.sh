#!/usr/bin/env bash
# Génère le fond animé SKIPPED A BEAT (œuvre de JIN2, @jin_22ee) dans ~/Pictures/Wallpapers.
# Sa licence interdit de redistribuer l'œuvre : elle est téléchargée chez l'artiste,
# et ni elle ni le rendu ne sont dans ce repo.
# Nécessite : python, ffmpeg, curl, noto-fonts.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HOME/Pictures/Wallpapers"
COMMIT="390f09b86a1b230c6ea58140cc5406f5ac67adad"
URL="https://raw.githubusercontent.com/JIN2-ASCII/-JIN2-ASCII/$COMMIT/SKIPPED-A-BEAT"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/static" "$OUT/animated" "$TMP/src"

echo "→ Téléchargement de l'œuvre"
for f in skipped_a_beat.py skipped_a_beat_frames.npz; do
    curl -fsS -o "$TMP/src/$f" "$URL/$f"
done
(cd "$TMP/src" && sha256sum -c --quiet) <<'SUMS'
4d2a2d16242ed82cc3eabe73592b44d761a6f178db7d53cdf5fb4630e693e6e4  skipped_a_beat.py
a26d37ef729f010b73f538721e23436c8e2f95e4a81dedbfc38e016ddb477a89  skipped_a_beat_frames.npz
SUMS

echo "→ Environnement Python temporaire"
python3 -m venv "$TMP/venv"
"$TMP/venv/bin/pip" install -q --disable-pip-version-check --only-binary=:all: numpy pygame-ce

echo "→ Rendu (une minute environ)"
nice "$TMP/venv/bin/python" -I "$HERE/render.py" "$TMP/src" "$TMP/skipped-a-beat.mp4" "$TMP/skipped-a-beat.png"
mv "$TMP/skipped-a-beat.png" "$OUT/static/"
mv "$TMP/skipped-a-beat.mp4" "$OUT/animated/"
# Durée d'un battement dans la vidéo : heartbeat.sh s'en sert pour suivre ton pouls
echo 1.6 > "$OUT/animated/skipped-a-beat.beat"
# Variante calme : la même vidéo (lien physique, pas de place en plus), à la vitesse d'origine
ln -f "$OUT/animated/skipped-a-beat.mp4" "$OUT/animated/skipped-a-beat-calme.mp4"
echo 1 > "$OUT/animated/skipped-a-beat-calme.speed"
echo "Terminé : $OUT"
