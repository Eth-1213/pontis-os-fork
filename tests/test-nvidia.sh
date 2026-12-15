#!/bin/bash
# Logique de pontis-nvidia avec des commandes simulées.
ici=$(cd "$(dirname "$0")/.." && pwd); sc=$ici/config/includes.chroot/usr/local/sbin/pontis-nvidia
echec=0
cas() { # nom, sortie lspci, sortie nvidia-detect, attendu dans le journal, apt attendu (0/1)
  t=$(mktemp -d); mkdir "$t/bin" "$t/debs"; touch "$t/debs/nvidia-driver_1_amd64.deb"
  printf '#!/bin/sh\necho "$LSPCI"\n' > "$t/bin/lspci"
  printf '#!/bin/sh\nprintf "%%s\\n" "$DETECT"\n' > "$t/bin/nvidia-detect"
  printf '#!/bin/sh\necho "$@" >> %s/apt\n' "$t" > "$t/bin/apt-get"
  for c in systemctl update-initramfs; do printf '#!/bin/sh\nexit 0\n' > "$t/bin/$c"; done
  chmod +x "$t"/bin/*
  LSPCI=$2 DETECT=$3 PATH="$t/bin:$PATH" PONTIS_NVIDIA_DIR="$t/debs" PONTIS_NVIDIA_ETAT="$t/etat" \
    PONTIS_NVIDIA_JOURNAL="$t/journal" sh "$sc"
  ok=1; grep -q "$4" "$t/journal" || ok=0
  [ "$(test -e "$t/apt" && echo 1 || echo 0)" = "$5" ] || ok=0
  [ $ok = 1 ] && echo "ok    $1" || { echo "ÉCHEC $1"; cat "$t/journal"; echec=1; }
  rm -rf "$t"
}
nv='01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GP107 [GeForce GTX 1050 Ti] [10de:1c82] (rev a1)'
cas "pas de carte NVIDIA"    '00:02.0 VGA compatible controller [0300]: Intel Corporation UHD [8086:3e92]' '' "pas de carte NVIDIA" 0
cas "carte récente"          "$nv" $'Uses the proprietary driver\nIt is recommended to install the\n    nvidia-driver\npackage.' "pilote NVIDIA installé" 1
cas "carte trop ancienne"    "$nv" $'Uses the nouveau driver' "nouveau" 0
cas "carte ancienne (470)"   "$nv" $'It is recommended to install the\n    nvidia-tesla-470-driver\npackage.' "" 1
exit $echec
