#!/bin/bash
# Builds the Pontis OS ISO. Run as root inside Debian 13 (privileged container).
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
WORK="${WORK:-/work}"
[ "$(id -u)" = 0 ] || { echo "Run this script as root." >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y live-build ca-certificates xz-utils
mkdir -p "$WORK/live" "$SRC/out"

cd "$WORK/live"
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
bash "$SRC/tools/pulsar-package" "$WORK/seed"
install -Dm644 "$WORK/seed/pulsar.deb" config/includes.chroot/var/lib/pontis-update/current.deb
# Boot menu image: replace the ones shipped with the live-build templates.
mkdir -p config/bootloaders
cp -a /usr/share/live/build/bootloaders/. config/bootloaders/
find config/bootloaders -name 'splash*' -print | while read -r f; do
  case "$f" in
    *.svg|*.svg.in) rm -f "$f"; cp "$SRC/artwork/splash.svg" "$f"; echo "Themed: $f" ;;
    *.png) rm -f "$f"; cp "$SRC/artwork/splash.png" "$f"; echo "Themed: $f" ;;
  esac
done
# Coming from Windows, execute permissions and line endings can be lost.
find config/hooks config/package-lists config/includes.chroot -type f ! -name '*.png' ! -name '*.deb' -exec sed -i 's/\r$//' {} +
chmod 755 config/hooks/normal/*.chroot config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/sbin/*
lb build
iso=$(ls ./*.iso | head -n1)
cp "$iso" "$SRC/out/pontis-os-amd64.iso"
(cd "$SRC/out" && sha256sum pontis-os-amd64.iso > pontis-os-amd64.iso.sha256)
echo "ISO ready: out/pontis-os-amd64.iso"
