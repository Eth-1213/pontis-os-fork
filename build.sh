#!/bin/bash
# Construit l'ISO de Passerelle OS. À lancer en root dans un Debian 13 (conteneur privilégié).
# NOYAU=perso  : compile le noyau Debian avec nos options (défaut, Secure Boot à désactiver)
# NOYAU=debian : garde le noyau signé de Debian (beaucoup plus rapide)
set -euo pipefail
NOYAU="${NOYAU:-perso}"
SRC="$(cd "$(dirname "$0")" && pwd)"
TRAVAIL="${TRAVAIL:-/work}"
[ "$(id -u)" = 0 ] || { echo "Lancez ce script en root." >&2; exit 1; }
case "$NOYAU" in perso|debian) ;; *) echo "NOYAU doit valoir perso ou debian" >&2; exit 1;; esac

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y live-build ca-certificates xz-utils
mkdir -p "$TRAVAIL/live" "$SRC/out"

if [ "$NOYAU" = perso ]; then
  apt-get install -y build-essential bc bison flex libssl-dev libelf-dev libdw-dev \
    dwarves rsync cpio kmod debhelper python3 linux-source-6.12 linux-config-6.12 zstd
  mkdir -p "$TRAVAIL/noyau"
  tar -C "$TRAVAIL/noyau" -xf /usr/src/linux-source-6.12.tar.xz
  cd "$TRAVAIL/noyau/linux-source-6.12"
  xzcat /usr/src/linux-config-6.12/config.amd64_none_amd64.xz > .config
  c=scripts/config
  # Android (Waydroid)
  $c --module ANDROID_BINDER_IPC --enable ANDROID_BINDERFS
  $c --enable PSI --disable PSI_DEFAULT_DISABLED
  # Windows 32 bits et lancement direct de binaires étrangers
  $c --enable IA32_EMULATION --module BINFMT_MISC
  # Conteneurs (Distrobox)
  $c --enable USER_NS --module OVERLAY_FS --module FUSE_FS
  # Sans les clés de signature de Debian
  $c --set-str SYSTEM_TRUSTED_KEYS "" --set-str SYSTEM_REVOCATION_KEYS ""
  # Compilation légère : DEBUG_INFO est un « choice » du noyau et scripts/config ne
  # sait pas décocher les autres branches. On réécrit donc le choix dans .config,
  # sinon olddefconfig revient à DWARF5 (noyau énorme, compilation interminable).
  for s in DEBUG_INFO DEBUG_INFO_DWARF DEBUG_INFO_DWARF4 DEBUG_INFO_DWARF5 \
           DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT DEBUG_INFO_BTF DEBUG_INFO_BTF_MODULES; do
    sed -i "/^CONFIG_$s=/d" .config
  done
  echo "CONFIG_DEBUG_INFO_NONE=y" >> .config
  make olddefconfig
  for o in ANDROID_BINDER_IPC ANDROID_BINDERFS BINFMT_MISC IA32_EMULATION DEBUG_INFO_NONE; do
    grep -Eq "^CONFIG_$o=(y|m)$" .config || { echo "Option noyau absente : $o" >&2; exit 1; }
  done
  if grep -Eq "^CONFIG_DEBUG_INFO_(DWARF|BTF)" .config; then
    echo "Debug du noyau toujours actif : le choix DEBUG_INFO_NONE n'a pas été retenu." >&2
    exit 1
  fi
  make -j"$(nproc)" bindeb-pkg LOCALVERSION=-passerelle
fi

cd "$TRAVAIL/live"
options=(
  --distribution trixie --architectures amd64
  --archive-areas "main contrib non-free non-free-firmware"
  --backports true --apt-recommends true
  --binary-images iso-hybrid --debian-installer none
  --iso-volume PASSERELLE
  --bootappend-live "boot=live components quiet splash locales=fr_CH.UTF-8 keyboard-layouts=ch keyboard-variants=fr timezone=Europe/Zurich"
)
[ "$NOYAU" = perso ] && options+=(--linux-packages none)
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
chmod 755 config/hooks/normal/*.chroot config/includes.chroot/usr/local/bin/*
if [ "$NOYAU" = perso ]; then
  mkdir -p config/includes.chroot/root/noyau
  cp "$TRAVAIL"/noyau/linux-image-*-passerelle_*.deb config/includes.chroot/root/noyau/
fi
lb build
iso=$(ls ./*.iso | head -n1)
cp "$iso" "$SRC/out/passerelle-os-amd64.iso"
(cd "$SRC/out" && sha256sum passerelle-os-amd64.iso > passerelle-os-amd64.iso.sha256)
echo "ISO prête : out/passerelle-os-amd64.iso"
