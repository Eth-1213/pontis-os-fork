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

import os, tempfile
import fonds as module

with tempfile.TemporaryDirectory() as tmp:
    cible, config = Path(tmp) / "connexion.conf", Path(tmp) / "pontis"
    cible.touch(); config.mkdir()
    os.environ.update(XDG_CONFIG_HOME=tmp, PONTIS_CONNEXION=str(cible))
    module.noter_connexion()
    assert cible.read_text() == "[General]\npont=londres\nnuit=true\n"
    (config / "fond").write_text(str(fonds / "ponts/Golden Gate.jpg")); (config / "light").touch()
    module.noter_connexion()
    assert cible.read_text() == "[General]\npont=golden-gate\nnuit=false\n"
    # le choix fait dans Paramètres passe avant le thème, sur le bureau comme sur la page de connexion
    jour = str(fonds / "ponts/Golden Gate.jpg")
    (config / "fond-mode").write_text("sombre")
    assert du_theme(jour) != jour and du_theme(jour, False) != jour
    module.noter_connexion()
    assert cible.read_text() == "[General]\npont=golden-gate\nnuit=true\n"
    (config / "light").unlink(); (config / "fond-mode").write_text("clair")
    assert du_theme(jour) == jour and du_theme(jour, True) == jour
    module.noter_connexion()
    assert cible.read_text() == "[General]\npont=golden-gate\nnuit=false\n"
    (config / "fond-mode").unlink()
    assert du_theme(jour) != jour
    (config / "fond").write_text(__file__)          # une photo personnelle : la page garde son pont
    module.noter_connexion()
    assert "golden-gate" in cible.read_text()

# chaque pont livré a ses images de connexion, de jour et de nuit, et la page le connaît
theme = racine / "share/sddm/themes/pontis"
page = (theme / "Main.qml").read_text()
for jour in [fonds / "pont.png", *sorted((fonds / "ponts").glob("*.jpg"))]:
    nom = module.pour_connexion(jour)
    assert f'"{nom}"' in page
    for image in [f"{nom}-nuit"] + ([nom] if nom != "londres" else []):
        for fin in ("fond.jpg", "devant.png", "flou.jpg"):
            assert (theme / "ponts" / f"{image}-{fin}").is_file(), (image, fin)
print("Fonds jour et nuit : OK")

# la bande « pont de devant » doit laisser passer le ciel, sinon elle cache l'heure
try:
    from PIL import Image
except ImportError:
    Image = None
if Image:
    for bande in (theme / "ponts").glob("*-devant.png"):
        assert Image.open(bande).getchannel("A").getextrema()[0] == 0, bande.name
