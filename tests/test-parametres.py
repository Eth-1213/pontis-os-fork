#!/usr/bin/python3
"""Teste les Paramètres Pontis. Lancer : xvfb-run -a python3 tests/test-parametres.py"""
import importlib.machinery, importlib.util, os, subprocess, sys, tempfile
from pathlib import Path

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-parametres"
spec = importlib.util.spec_from_loader("p", importlib.machinery.SourceFileLoader("p", str(chemin)))
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

assert p.analyser_volume("Volume: 0.45") == (45, False)
assert p.analyser_volume("Volume: 1.00 [MUTED]") == (100, True)
assert p.analyser_volume("") == (None, False)
assert p.analyser_reseaux("wifi:connected:Maison\nethernet:unavailable:\nloopback:unmanaged:\nwifi:connecting (getting IP configuration):X") == \
    [("wifi", True, "Maison"), ("ethernet", False, ""), ("wifi", False, "X")]
assert p.analyser_ecrans("eDP-1 \"Panneau\"\n  Modes:\n    1920x1080 px, 60.000000 Hz\n    2560x1600 px, 60.000000 Hz (preferred, current)\n") == [("eDP-1", "2560x1600 à 60 Hz")]
infos = dict(p.infos_systeme()); assert infos["Système"] == "Pontis OS" and "Go" in infos["Mémoire"]
assert p.fond_actuel() == p.FOND_DEFAUT
p.ecrire("fond", "/inexistant.png"); assert p.fond_actuel() == p.FOND_DEFAUT  # un fond disparu ne casse pas la session
p.ecrire("veille", "15"); assert p.lire(p.CONFIG / "veille") == "15"

# --appliquer sans swaybg ni swayidle installés : ne plante pas
assert subprocess.run([sys.executable, str(chemin), "--appliquer"], env={**os.environ, "PATH": "/usr/bin:/bin"}).returncode == 0

# Fenêtre réelle : chaque page se construit, la navigation fonctionne
from gi.repository import Gio
Gtk, Parametres = p.interface()
app = Gtk.Application(application_id="org.pontis.TestParametres", flags=Gio.ApplicationFlags.NON_UNIQUE)
fen = Parametres(app, "energie")
assert fen.pile.get_visible_child_name() == "energie"
for cle, *_ in fen.pages:
    fen.pile.set_visible_child_name(cle)
fen.changer_veille(30); assert p.lire(p.CONFIG / "veille") == "30" and "30" in fen.etat_veille.get_text()
fen.changer_veille(0); assert "Jamais" in fen.etat_veille.get_text()
# Fond d'écran : les fonds Pontis, puis « choisir une image » ; le choix est retenu
def noms():
    return [b.nom_fond for b in fen.fonds.get_children()]
t = p.traductions_parametres.textes()
assert fen.pages[0][0] == "fond" and noms() == [t["pont"], t["noir"], t["blanc"], t["choisir"]]
fen.changer_fond(str(p.FONDS / "noir.png")); assert p.fond_actuel().endswith("noir.png") and len(noms()) == 4
perso = p.CONFIG / "moi.png"; perso.write_bytes((p.FONDS / "blanc.png").read_bytes())
fen.changer_fond(str(perso)); assert noms()[3] == "moi" and len(noms()) == 5
fen.changer_fond(None); assert p.fond_actuel() == p.FOND_DEFAUT
print("Paramètres : OK")
