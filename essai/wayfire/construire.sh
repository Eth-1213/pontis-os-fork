#!/bin/sh
# Construit les deux greffons Pontis pour Wayfire. Usage : construire.sh <sources de wayfire> <dossier de sortie>
# Demande : g++ pkg-config wayfire-dev libwlroots-0.18-dev libwf-config-dev libglm-dev libgles-dev libcairo2-dev
set -e
ici=$(cd "$(dirname "$0")" && pwd); src=$1; sortie=$2; tmp=$(mktemp -d)
mkdir -p "$sortie"
options="-shared -fPIC -O2 -std=c++17 -DWLR_USE_UNSTABLE -DWAYFIRE_PLUGIN"
paquets="wayfire wlroots-0.18 wf-config pixman-1 cairo glesv2"
g++ $options $(pkg-config --cflags $paquets) "$ici/pontis-anim.cpp" -o "$sortie/libpontis-anim.so" $(pkg-config --libs cairo glesv2)
cp "$src"/plugins/blur/* "$tmp/"
patch -d "$tmp" -p1 < "$ici/flou.patch"
g++ $options $(pkg-config --cflags $paquets) "$tmp"/blur.cpp "$tmp"/blur-base.cpp "$tmp"/box.cpp "$tmp"/gaussian.cpp \
    "$tmp"/kawase.cpp "$tmp"/bokeh.cpp -o "$sortie/libpontis-flou.so" $(pkg-config --libs glesv2)
rm -r "$tmp"
