#!/usr/bin/env python3
"""Inventaire et hub : sources simulées, désinstallations réelles dans un dossier temporaire."""
import os, pathlib, sys, tempfile
racine = pathlib.Path(__file__).resolve().parent.parent
bin_ = racine / "config/includes.chroot/usr/local/bin"
sys.path.insert(0, str(racine / "config/includes.chroot/usr/local/lib/pontis"))
t = pathlib.Path(tempfile.mkdtemp()); (t / "bin").mkdir()
def faux(nom, script):
    f = t / "bin" / nom; f.write_text("#!/bin/sh\n" + script + "\n"); f.chmod(0o755)
faux("waydroid", 'printf "Name: F-Droid\\npackageName: org.fdroid.fdroid\\n\\nName: Réglages\\npackageName: com.android.settings\\n"')
faux("flatpak", 'printf "org.gimp.GIMP\\tGIMP\\n"')
faux("dpkg", 'for a in "$@"; do case "$a" in */outil.desktop) echo "outil: $a";; */systeme.desktop) echo "systeme: $a";; esac; done')
faux("wineserver", "exit 0")
faux("pkexec", "exit 0")
os.environ.update(HOME=str(t / "home"), PATH=f"{t/'bin'}:{bin_}:{os.environ['PATH']}",
                  PONTIS_APPLICATIONS=str(t / "apps"), PONTIS_BASE=str(t / "base"))
for d in ("home", "apps"): (t / d).mkdir()
(t / "base").write_text("systeme\n")
def desktop(chemin, **champs):
    chemin = pathlib.Path(chemin); chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text("[Desktop Entry]\nType=Application\n" + "".join(f"{k}={v}\n" for k, v in champs.items()))
desktop(t / "apps/outil.desktop", Name="Outil Debian", Icon="utilities-terminal")
desktop(t / "apps/systeme.desktop", Name="Application système")
desktop(t / "apps/cache.desktop", Name="Cachée", NoDisplay="true")
h = t / "home"; d = h / ".local/share"
pref = d / "pontis/wine/MonJeu"; pref.mkdir(parents=True)
(pref / "pontis.json").write_text('{"nom": "Mon Jeu", "exe": "/inexistant.exe"}')
desktop(d / "applications/wine/Programs/MonJeu.desktop", Name="Mon Jeu", Exec=f'env WINEPREFIX="{pref}" wine start x')
(d / "pontis/wine/Portable").mkdir(); (d / "pontis/wine/Portable/pontis.json").write_text('{"nom": "Portable", "exe": "/inexistant.exe"}')
(h / "Applications").mkdir(); (h / "Applications/Outil_Cool.AppImage").write_text("x")
desktop(d / "applications/pontis-Outil_Cool.desktop", Name="Outil Cool", Exec="pontis-bac appimage x")
(d / "pontis/home/Outil_Cool").mkdir(parents=True)
desktop(d / "applications/pontis-fedora-gimp.desktop", Name="GIMP (on pontis-fedora)", Exec="/usr/bin/distrobox-enter -n pontis-fedora -e gimp %U")
desktop(d / "applications/autre.desktop", Name="Autre", Exec="/usr/bin/distrobox-enter -n ma-boite -e x")

import apps as inv
liste, notes = inv.scanner()
par = {}
for a in liste: par.setdefault(a.source, []).append(a)
echec = 0
def verif(nom, ok):
    global echec
    print("ok   " if ok else "ÉCHEC", nom); echec |= not ok
noms = lambda s: sorted(a.nom for a in par.get(s, []))
verif("windows", noms("windows") == ["Mon Jeu", "Portable"])
verif("windows : sans fichier ni entrée, pas de lancement", [a for a in par["windows"] if a.nom == "Portable"][0].lancer == [])
verif("android", noms("android") == ["F-Droid", "Réglages"])
verif("android : le système n'est pas désinstallable", [a for a in par["android"] if a.nom == "Réglages"][0].retirer is None)
verif("flatpak", noms("flatpak") == ["GIMP"])
verif("appimage", noms("appimage") == ["Outil Cool"])
verif("debian", noms("debian") == ["Application système", "Outil Debian"])
verif("debian : le système est protégé", {a.nom: a.systeme for a in par["debian"]} == {"Application système": True, "Outil Debian": False})
verif("fedora", noms("fedora") == ["GIMP"] and "arch" not in par)

def trouver(cle): return next(a for a in liste if a.cle == cle)
ok, msg = inv.executer(trouver("appimage:Outil_Cool"))
verif("désinstaller AppImage", ok and not (h / "Applications/Outil_Cool.AppImage").exists()
      and not (d / "applications/pontis-Outil_Cool.desktop").exists() and not (d / "pontis/home/Outil_Cool").exists())
ok, msg = inv.executer(trouver("windows:MonJeu"))
verif("désinstaller Windows", ok and not pref.exists() and not (d / "applications/wine/Programs/MonJeu.desktop").exists())
ok, msg = inv.executer(trouver("android:com.android.settings"))
verif("refus de désinstaller le système", not ok)
ok, msg = inv.executer(trouver("debian:outil"))
verif("désinstaller Debian (pkexec simulé)", ok)

# Fenêtre réelle, hors écran
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
import importlib.machinery, importlib.util
app = QApplication(sys.argv)
QIcon.setThemeSearchPaths([str(racine / "config/includes.chroot/usr/share/icons")] + QIcon.themeSearchPaths())
QIcon.setThemeName("Pontis")
loader = importlib.machinery.SourceFileLoader("hub", str(bin_ / "pontis-hub"))
module = importlib.util.module_from_spec(importlib.util.spec_from_loader("hub", loader)); loader.exec_module(module)
# Réinstalle des applications pour la capture
(h / "Applications/Outil_Cool.AppImage").write_text("x")
desktop(d / "applications/pontis-Outil_Cool.desktop", Name="Outil Cool", Exec="pontis-bac appimage x")
def attendre(ms):
    b = QEventLoop(); QTimer.singleShot(ms, b.quit); b.exec()
f = module.Hub(); f.resize(900, 560); f.show(); attendre(2500)
verif("fenêtre : catégories", f.categories.count() == 8 and "Toutes" in f.categories.item(0).text())
verif("fenêtre : liste", f.liste.count() >= 4)
f.recherche.setText("outil"); attendre(200)
verif("fenêtre : recherche", f.liste.count() == 2)
f.recherche.setText(""); f.categories.setCurrentRow(0); attendre(200)
(racine / "docs").mkdir(exist_ok=True)
verif("capture", f.grab().save(str(racine / "docs/hub.png")))
sys.exit(echec)
