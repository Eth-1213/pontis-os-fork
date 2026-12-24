#!/bin/sh
# Compile l'animation des fenêtres pour la version de wlroots installée : pontis-fenetres.sh <sortie.so>
set -e
ici=$(dirname "$(readlink -f "$0")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
# Debian ne fournit pas ce fichier : seuls ces deux types servent à lire les structures de wlroots.
echo 'enum zwlr_layer_shell_v1_layer { PONTIS_COUCHE };
enum zwlr_layer_surface_v1_keyboard_interactivity { PONTIS_CLAVIER };' > "$t/wlr-layer-shell-unstable-v1-protocol.h"
wayland-scanner server-header /usr/share/wayland-protocols/stable/xdg-shell/xdg-shell.xml "$t/xdg-shell-protocol.h"
gcc -O2 -Wall -Werror=implicit-function-declaration -shared -fPIC -I"$t" -o "$1" "$ici/pontis-fenetres.c" \
    $(pkg-config --cflags --libs wlroots-0.18 wayland-server cairo libdrm pixman-1) -lm
