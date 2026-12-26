#!/usr/bin/python3
"""Bureau : couleurs, icônes, recherche d'applications, langues. Aucun écran nécessaire."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

R = Path(__file__).resolve().parents[1]
C = R / "config/includes.chroot"
sys.path.insert(0, str(C / "usr/local/lib/pontis"))
import couleurs
import traductions_bienvenue
import traductions_bureau

# couleurs : chacune a ses douze icônes (entières et « -verre ») et la corbeille du dock, claires et sombres
noms = sorted(p.stem for p in (R / "tools/icones").glob("*.svg"))
assert len(noms) == 12, noms
for mode in ("clair", "sombre"):
    for famille, *_reste, valeur in couleurs.COULEURS:
        d = C / f"usr/share/icons/Pontis/variantes/{mode}-{famille}"
        corbeille = ["corbeille" + s for s in ("", "-pleine", "-a1", "-a2", "-a3", "-a4", "-a5", "-a6", "-p1", "-p2", "-p3")]
        assert sorted(p.stem for p in d.iterdir()) == sorted("pontis-" + n for n in noms + [n + "-verre" for n in noms] + corbeille), d
        assert couleurs.famille(valeur.upper()) == famille
assert [couleurs.famille(c) for c in ("#3b82f6", "#f59e0b", "#8b5cf6", "#808080")] == ["bleu", "jaune", "violet", "graphite"] \
    or couleurs.famille("#f59e0b") == "orange"
assert couleurs.encre("#2ec4b6") == "#000000" and couleurs.encre("#822ee1") == "#ffffff"
assert couleurs.variante("auto", True, "#2ec4b6") == "sombre-turquoise"      # fond foncé dans les deux thèmes
assert couleurs.variante("auto", False, "#2ec4b6") == "sombre-turquoise"
assert couleurs.variante("clair", False, "#ec1927") == "clair-rouge"

# chaque application Pontis visible a une de ces icônes
for f in (C / "usr/share/applications").glob("pontis-*.desktop"):
    texte = f.read_text()
    icone = re.search("^Icon=(.*)$", texte, re.M)[1]
    assert "NoDisplay=true" in texte or icone.removeprefix("pontis-") in noms, (f.name, icone)

# pontis-style : fichiers écrits, lien des icônes, menu du clic droit
with tempfile.TemporaryDirectory() as t:
    env = {"PATH": "/usr/bin:/bin", "HOME": t, "LANG": "fr_FR.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}

    def style(*args):
        return subprocess.run([sys.executable, C / "usr/local/bin/pontis-style", *args], env=env).returncode
    lien = Path(t, ".local/share/icons/Pontis/courant")
    css = Path(t, ".config/pontis/pulsar.css")
    assert style("--init") == 0 and os.readlink(lien).endswith("/sombre-turquoise") and "#1d1d1e" in css.read_text()
    assert style("PontisClair") == 0 and os.readlink(lien).endswith("/sombre-turquoise") and "panel #ffffff" in css.read_text()
    assert style("--accent-color", "#822ee1") == 0 and os.readlink(lien).endswith("/sombre-violet")
    assert style("--icones", "sombre") == 0 and os.readlink(lien).endswith("/sombre-violet")
    assert style("--icones", "nimporte") == 2 and style("--accent-color", "rouge") == 2
    menu = ET.parse(Path(t, ".config/labwc/menu.xml"))
    assert [i.get("label") for i in menu.iter("item")] == ["Applications", "Rechercher", "Paramètres…"]
    Path(t, ".config/pontis/accent").write_text("cassé")
    assert style("--init") == 0 and couleurs.DEFAUT in css.read_text()
ET.parse(C / "etc/xdg/labwc/rc.xml")
ET.parse(C / "etc/xdg/labwc/menu.xml")

# langues : les mêmes que l'assistant, anglais par défaut
assert set(traductions_bureau.T) == set(traductions_bienvenue.T)
assert all(all(t.values()) for t in traductions_bureau.T.values())
assert traductions_bureau.textes({"LANG": "fr_FR.UTF-8"})["fichier"] == "Fichier"
assert traductions_bureau.textes({"LANG": "C"})["fichier"] == traductions_bureau.textes({})["fichier"] == "File"

# recherche et classement
chargeur = importlib.machinery.SourceFileLoader("shell", str(C / "usr/local/bin/pontis-shell"))
shell = importlib.util.module_from_spec(importlib.util.spec_from_loader("shell", chargeur))
chargeur.exec_module(shell)
apps = [("Écran", "affichage", "systeme"), ("Notes", "texte", "outils"), ("Pense-bête", "note", "outils"), ("Mes notes", "", "outils")]
assert {"zutty", "Waydroid", "gparted", "nm-connection-editor", "systemsettings"} <= shell.CACHEES
assert not any(c.startswith("pontis-") or c.startswith("calamares") for c in shell.CACHEES)
assert [a[0] for a in shell.filtrer(apps, "not")] == ["Notes", "Mes notes", "Pense-bête"]
assert [a[0] for a in shell.filtrer(apps, " ECR ", "outils")] == ["Écran"]
assert [a[0] for a in shell.filtrer(apps, "", "systeme")] == ["Écran"] and len(shell.filtrer(apps, "")) == 4
assert shell.categorie("Utility;Graphics;") == "outils" and shell.categorie(None) == "autres" and shell.categorie("Game;") == "jeux"
connus = {"pontis-fichiers": "pontis-fichiers", "org.gimp.GIMP": "org.gimp.GIMP"}
assert shell.identifiant(["org.pontis.Fichiers"], connus) == "pontis-fichiers"
assert shell.identifiant(["org.gimp.GIMP"], connus) == "org.gimp.GIMP" and shell.identifiant([], connus) is None
print("bureau : ok")
