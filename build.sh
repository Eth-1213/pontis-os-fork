#!/bin/bash
# Builds the Pontis OS ISO. Run as root inside Debian 13 (privileged container).
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
WORK="${WORK:-/work}"
[ "$(id -u)" = 0 ] || { echo "Run this script as root." >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y live-build ca-certificates xz-utils
arch=$(dpkg --print-architecture)
case "$arch" in amd64|arm64) ;; *) exit 2 ;; esac
if [[ "$arch" == arm64 ]]; then apt-get install -y python3; fi
mkdir -p "$WORK/live" "$SRC/out"

cd "$WORK/live"
options=(
  --distribution trixie --architectures "$arch"
  --archive-areas "main contrib non-free non-free-firmware"
  --backports true --apt-recommends true
  --binary-images iso-hybrid --debian-installer none
  --iso-volume PONTIS
  --bootappend-live "boot=live components quiet splash loglevel=3 vt.global_cursor_default=0 plymouth.ignore-serial-consoles locales=fr_CH.UTF-8 keyboard-layouts=ch keyboard-variants=fr timezone=Europe/Zurich hostname=pontis noeject"
)
# Fast local ARM builds for UTM. mksquashfs uses the available guest CPUs.
if [[ "$arch" == arm64 ]]; then
  options+=(--chroot-squashfs-compression-type zstd --chroot-squashfs-compression-level 6)
fi
lb config "${options[@]}"
cp -a "$SRC/config/." config/
if [[ "$arch" == arm64 ]]; then bash "$SRC/tools/arm64-profile" config; fi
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
# No text menu: straight to the Pontis animation. Esc during the first second still shows it.
printf '\nset timeout_style=hidden\nset timeout=1\n' >> config/bootloaders/grub-pc/config.cfg
sed -i '/^insmod play$/d; /^play /d' config/bootloaders/grub-pc/config.cfg      # no beep
sed -i 's/^timeout 0$/timeout 10/' config/bootloaders/isolinux/isolinux.cfg    # BIOS: 1 s, not forever
# Pontis Boot: our own UEFI program, plays the animation before Linux (hidden GRUB starts it).
apt-get install -y clang lld gnu-efi
efi_arch=x86_64; [[ "$arch" == arm64 ]] && efi_arch=aarch64
bash "$SRC/tools/pontis-boot" config/includes.binary/boot/pontis/boot.efi "$efi_arch"
install -Dm644 config/includes.binary/boot/pontis/boot.efi config/includes.chroot/boot/pontis/boot.efi
sed -i '1i if [ "$grub_platform" = efi -a "$lockdown" != y -a -e /boot/pontis/boot.efi ]; then\n  insmod chain\n  chainloader /boot/pontis/boot.efi live\n  boot\n  clear\nfi' config/bootloaders/grub-pc/config.cfg
# No errors on screen (some video drivers do not exist on ARM) and no jump to 800x600.
sed -i '/^ *insmod \(efi_uga\|video_bochs\|video_cirrus\)$/d; s/^\( *\)insmod efi_gop$/\1insmod all_video/; s/^\( *\)set gfxmode=800x600$/\1set gfxmode=auto/' config/bootloaders/grub-pc/config.cfg
# Coming from Windows, execute permissions and line endings can be lost.
find config/hooks config/package-lists config/includes.chroot -type f ! -name '*.png' ! -name '*.bin' ! -name '*.efi' ! -name '*.deb' -exec sed -i 's/\r$//' {} +
chmod 755 config/hooks/normal/*.chroot config/includes.chroot/etc/grub.d/* config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/sbin/*
lb build
iso=$(ls ./*.iso | head -n1)
cp "$iso" "$SRC/out/pontis-os-$arch.iso"
(cd "$SRC/out" && sha256sum pontis-os-$arch.iso > pontis-os-$arch.iso.sha256)
echo "ISO ready: out/pontis-os-$arch.iso"
