#!/usr/bin/env python3
"""Échantillonne terres.png (Natural Earth, domaine public, via world-atlas land-110m) en points « terre » du globe."""
import math
from pathlib import Path
from PIL import Image

ici = Path(__file__).resolve().parent
masque = Image.open(ici / "terres.png").convert("L"); L, H = masque.size; px = masque.load()
NP, PHI = 9000, (1 + 5 ** .5) / 2
lignes = []
for i in range(NP):
    la = math.degrees(math.asin(1 - 2 * (i + .5) / NP))
    lo = math.degrees((2 * math.pi * i / PHI + math.pi) % (2 * math.pi) - math.pi)
    if la >= -60 and px[min(L - 1, int((lo + 180) / 360 * L)), min(H - 1, int((90 - la) / 180 * H))] > 127:
        lignes.append(f"{lo:.1f} {la:.1f}")
(ici.parents[1] / "config/includes.chroot/usr/local/share/pontis/bienvenue/terres.txt").write_text("\n".join(lignes) + "\n")
print(len(lignes), "points")
