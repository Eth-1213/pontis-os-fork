#!/bin/bash
# Construit l'ISO de Pontis OS. À lancer en root dans un Debian 13 (conteneur privilégié).
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
TRAVAIL="${TRAVAIL:-/work}"
[ "$(id -u)" = 0 ] || { echo "Lancez ce script en root." >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y live-build ca-certificates xz-utils
mkdir -p "$TRAVAIL/live" "$SRC/out"

cd "$TRAVAIL/live"
options=(
  --distribution trixie --architectures amd64
  --archive-areas "main contrib non-free non-free-firmware"
  --backports true --apt-recommends true
  --binary-images iso-hybrid --debian-installer none
  --iso-volume PONTIS
  --bootappend-live "boot=live components quiet splash locales=fr_CH.UTF-8 keyboard-layouts=ch keyboard-variants=fr timezone=Europe/Zurich"
)
lb config "${options[@]}"
cp -a "$SRC/config/." config/
# Image du menu de démarrage : on remplace celles des modèles de live-build.
mkdir -p config/bootloaders
cp -a /usr/share/live/build/bootloaders/. config/bootloaders/
find config/bootloaders -name 'splash*' -print | while read -r f; do
  case "$f" in
    *.svg|*.svg.in) rm -f "$f"; cp "$SRC/artwork/splash.svg" "$f"; echo "Habillage : $f" ;;
    *.png) rm -f "$f"; cp "$SRC/artwork/splash.png" "$f"; echo "Habillage : $f" ;;
  esac
done
# Depuis Windows, les droits d'exécution et les fins de ligne peuvent se perdre.
find config/hooks config/package-lists config/includes.chroot -type f ! -name '*.png' -exec sed -i 's/\r$//' {} +
chmod 755 config/hooks/normal/*.chroot config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/sbin/*
lb build
iso=$(ls ./*.iso | head -n1)
cp "$iso" "$SRC/out/pontis-os-amd64.iso"
(cd "$SRC/out" && sha256sum pontis-os-amd64.iso > pontis-os-amd64.iso.sha256)
echo "ISO prête : out/pontis-os-amd64.iso"
