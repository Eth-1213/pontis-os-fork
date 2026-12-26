#!/bin/sh
# Construit les deux greffons Pontis pour Wayfire. Usage : sh pontis-wayfire.sh <dossier de sortie>
set -e
ici=$(cd "$(dirname "$0")" && pwd)/pontis-wayfire; sortie=$1
mkdir -p "$sortie"
options="-shared -fPIC -O2 -std=c++17 -DWLR_USE_UNSTABLE -DWAYFIRE_PLUGIN"
paquets="wayfire wlroots-0.18 wf-config pixman-1 cairo glesv2"
# shellcheck disable=SC2046,SC2086
g++ $options $(pkg-config --cflags $paquets) "$ici/anim.cpp" -o "$sortie/libpontis-anim.so" $(pkg-config --libs cairo glesv2)
f=$ici/flou
g++ $options $(pkg-config --cflags $paquets) "$f/blur.cpp" "$f/blur-base.cpp" "$f/box.cpp" "$f/gaussian.cpp" \
    "$f/kawase.cpp" "$f/bokeh.cpp" -o "$sortie/libpontis-flou.so" $(pkg-config --libs glesv2)
