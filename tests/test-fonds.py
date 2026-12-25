#!/usr/bin/env python3
"""Le fond d'écran suit le thème : la version de nuit en sombre, quand elle existe."""
import sys
from pathlib import Path

racine = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr"
sys.path.insert(0, str(racine / "local/lib/pontis"))
sys.dont_write_bytecode = True
from fonds import du_theme

fonds = racine / "share/wallpapers/Pontis"
for jour in (fonds / "pont.png", fonds / "ponts/Golden Gate.jpg"):
    nuit = du_theme(str(jour), True)
    assert nuit != str(jour) and Path(nuit).parent.name == "nuit" and Path(nuit).is_file()
    assert du_theme(str(jour), False) == str(jour)
assert du_theme("/tmp/ma-photo.png", True) == "/tmp/ma-photo.png"
print("Fonds jour et nuit : OK")
