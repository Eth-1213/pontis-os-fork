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
t = p.traductions_parametres.textes()
def noms(): return [b.nom_fond for b in fen.cartes_fonds]
assert fen.pages[0][0] == "fond" and noms() == [t["ajouter"], "Tower Bridge", "Ada", "Brooklyn", "Calatrava", "Chaban-Delmas", "Erasmus", "George Washington", "Golden Gate", "Indian River", "Köhlbrand", "Molenbrug", "Rafael Urdaneta", "Rama VIII", "Rion-Antirion", "Russky", "Severin", "Świętokrzyski", "Vasco da Gama", "Yavuz Sultan Selim", "Zolotoy Rog"]
p.MES_FONDS = p.CONFIG / "fonds"
perso = p.CONFIG / "moi.png"; perso.write_bytes((p.FONDS / "pont.png").read_bytes())
fen.ajouter_fond(str(perso)); assert noms() == [t["ajouter"], "Tower Bridge", "Ada", "Brooklyn", "Calatrava", "Chaban-Delmas", "Erasmus", "George Washington", "Golden Gate", "Indian River", "Köhlbrand", "Molenbrug", "Rafael Urdaneta", "Rama VIII", "Rion-Antirion", "Russky", "Severin", "Świętokrzyski", "Vasco da Gama", "Yavuz Sultan Selim", "Zolotoy Rog", "moi"] and p.fond_actuel() == str(p.MES_FONDS / "moi.png")
fen.ajouter_fond(str(perso)); assert len(noms()) == 22                                  # pas deux fois la même
perso.unlink(); fen.changer_fond(None); assert p.fond_actuel() == p.FOND_DEFAUT and "moi" in noms()   # la photo reste
# Clair, sombre ou auto : trois aperçus pour un fond qui a une nuit, et les vignettes suivent
golden = str(p.FONDS / "ponts/Golden Gate.jpg")
fen.changer_fond(golden)
assert [c.nom_fond for c in fen.cartes_modes] == [t["auto"], t["clair"], t["sombre"]]
assert [len(c.versions) for c in fen.cartes_modes] == [2, 1, 1] and len(fen.cartes_fonds[1].versions) == 2
fen.changer_mode_fond("sombre")
assert p.lire(p.CONFIG / "fond-mode") == "sombre" and Path(fen.cartes_fonds[1].versions[0]).parent.name == "nuit"
fen.changer_mode_fond("auto"); assert not (p.CONFIG / "fond-mode").exists()
fen.changer_fond(str(p.MES_FONDS / "moi.png")); assert fen.cartes_modes == []          # pas de nuit : pas de choix
# Crédits photographiques : un par pont livré, les mêmes que dans CREDITS.txt, et la carte s'ouvre puis se ferme
texte = (p.FONDS / "CREDITS.txt").read_text(encoding="utf-8")
assert [c[0] for c in p.credits.PONTS] == [n or "Tower Bridge" for n, _c in p.ponts()]
for _nom, _titre, auteur, licence, page in p.credits.PONTS:
    assert auteur in texte and page in texte and licence in texte and licence in p.credits.LICENCES, page
from gi.repository import GLib
def attendre(condition):
    fin = GLib.get_monotonic_time() + 3_000_000
    while not condition() and GLib.get_monotonic_time() < fin:
        GLib.MainContext.default().iteration(False)
    assert condition()
fen.animer = True
fen.bouton_credits.clicked()
assert len(fen.lignes_credits) == 20
attendre(lambda: fen.etat_credits["taille"] == 1)
from unittest import mock
with mock.patch.object(Gio.AppInfo, "get_default_for_uri_scheme", return_value=None):
    assert fen.ouvrir_lien(None, p.credits.PONTS[0][4]) and fen.avis_credits.get_text() == t["copie"]
fen.fermer_credits(); attendre(lambda: fen.carte_credits is None)
print("Paramètres : OK")
