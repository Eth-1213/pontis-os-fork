#!/usr/bin/env python3
"""Pilote la vraie fenêtre (hors écran) avec de fausses commandes d'installation."""
import importlib.machinery, importlib.util, os, pathlib, sys, tempfile
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

racine = pathlib.Path(__file__).resolve().parent.parent
binaires = racine / "config/includes.chroot/usr/local/bin"
t = pathlib.Path(tempfile.mkdtemp()); (t / "bin").mkdir()
def faux(nom, script):
    f = t / "bin" / nom; f.write_text("#!/bin/sh\n" + script + "\n"); f.chmod(0o755)
faux("pkexec", 'sleep 2; case "$*" in *casse*) echo "E: dépendance introuvable"; exit 100;; esac; echo "Paramétrage…"')
faux("wine", "sleep 1")
os.environ.update(PATH=f"{t/'bin'}:{binaires}:{os.environ['PATH']}", HOME=str(t))

loader = importlib.machinery.SourceFileLoader("installer", str(binaires / "pontis-installer"))
module = importlib.util.module_from_spec(importlib.util.spec_from_loader("installer", loader))
loader.exec_module(module)
app = QApplication(sys.argv)
QIcon.setThemeSearchPaths([str(racine / "config/includes.chroot/usr/share/icons")])
QIcon.setThemeName("Pontis")

def attendre(ms):
    boucle = QEventLoop(); QTimer.singleShot(ms, boucle.quit); boucle.exec()

captures = []
echec = 0
for nom, marque, capture in (("MonJeu.deb", "@@OK", True), ("casse.deb", "@@ERREUR", True), ("outil.exe", "@@OK", False)):
    (t / nom).touch()
    f = module.Fenetre(str(t / nom)); f.show(); attendre(200)
    f.valider.click(); attendre(900)
    anime = f.barre.isVisible() and f.barre.maximum() == 0
    if capture and nom == "MonJeu.deb":
        captures.append(f.grab())
    for _ in range(60):
        if f.annuler.text() == "Fermer":
            break
        attendre(200)
    ok = anime and f.resultat is not None and f.resultat[0] == marque
    print("ok   " if ok else "ÉCHEC", nom, anime, f.resultat); echec |= not ok
    if capture:
        captures.append(f.grab())
    f.close()

# La progression du téléchargement d'Android devient un vrai pourcentage.
(t / "a.apk").touch()
f = module.Fenetre(str(t / "a.apk")); f.show()
f.traiter("[Downloading]  200.00 MB/800.00 MB   5000.00 kB/s(approx.)")
ok = f.barre.value() == 25
print("ok   " if ok else "ÉCHEC", "pourcentage", f.barre.value()); echec |= not ok

from PyQt6.QtGui import QColor, QPainter, QPixmap
planche = QPixmap(sum(c.width() for c in captures) + 20 * (len(captures) + 1), max(c.height() for c in captures) + 40)
planche.fill(QColor("#1d3f72"))
p, x = QPainter(planche), 20
for c in captures:
    p.drawPixmap(x, 20, c); x += c.width() + 20
p.end()
(racine / "docs").mkdir(exist_ok=True)
if not planche.save(str(racine / "docs/fenetre-installation.png")):
    print("ÉCHEC enregistrement de l'aperçu"); echec = 1
sys.exit(echec)
