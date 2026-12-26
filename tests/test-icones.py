#!/usr/bin/python3
"""Teste les fichiers posés sur le bureau. Lancer : xvfb-run -a python3 tests/test-icones.py"""
import importlib.machinery, importlib.util, os, sys, tempfile, time
from pathlib import Path

perso = Path(tempfile.mkdtemp())
os.environ.update(HOME=str(perso), XDG_CONFIG_HOME=str(perso / ".config"), XDG_DATA_HOME=str(perso / ".local/share"),
                  LANG="C.UTF-8", LC_ALL="C.UTF-8")
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-icones"
spec = importlib.util.spec_from_loader("icones", importlib.machinery.SourceFileLoader("icones", str(chemin)))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import dossiers
Gtk, Gdk = m.Gtk, m.Gdk

bureau = perso / "Desktop"; bureau.mkdir()
(bureau / "b10.txt").write_text("x"); (bureau / "b2.txt").write_text("y"); (bureau / "Zoo").mkdir()
(bureau / ".cache").write_text("")
assert [p.name for p in m.lister(bureau)] == ["Zoo", "b2.txt", "b10.txt"]
# En colonnes depuis la droite, sans passer sous les barres ni le dock
pos = m.places(8, 1280, 800)
assert pos[0] == (1280 - m.DROITE - m.CASE_L, m.HAUT) and pos[1][1] == m.HAUT + m.CASE_H
assert pos[6] == (pos[0][0] - m.CASE_L, m.HAUT) and max(y for _x, y in pos) + m.CASE_H <= 800 - m.BAS
# Déposer : jamais d'écrasement, ni de dossier dans lui-même, ni de dossier protégé déplacé
(perso / "b2.txt").write_text("autre")
assert [p.name for p in m.deposer([perso / "b2.txt"], bureau)] == ["b2 (2).txt"] and (bureau / "b2.txt").read_text() == "y"
assert m.deposer([bureau / "Zoo"], bureau / "Zoo") == [] and m.deposer([bureau / "b2.txt"], bureau) == []
dossiers.creer()
assert m.deposer([perso / "Documents"], bureau) == [] and (perso / "Documents").is_dir()


def attendre(secondes=.3):
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(.01)


fenetre = Gtk.Window(); icones = m.Icones(bureau); fenetre.add(icones)
fenetre.set_default_size(1280, 800); fenetre.show_all(); attendre()
assert len(icones.elements) == 4
x, y = icones.positions()[0]
assert icones.sous(x + 50, y + 30).name == "Zoo" and icones.sous(100, 100) is None
(bureau / "neuf.txt").write_text("n"); attendre(.8)
assert "neuf.txt" in [p.name for p in icones.elements] and not icones.arrivees
assert icones.renommer(bureau / "neuf.txt", "vieux.txt") and not icones.renommer(bureau / "vieux.txt", "b2.txt")
assert not icones.renommer(bureau / "vieux.txt", "a/b") and (bureau / "vieux.txt").read_text() == "n"
# Clic droit : sur le fond, les commandes du système ; sur un fichier, les siennes
assert [e and e[0] for e in icones.entrees_menu(None)] == ["nouveau_dossier", "ranger", "aligner_grille", None,
                                                             "fond_ecran", "apparence"]
icones.choix = {str(bureau / "b2.txt")}
assert [e and e[0] for e in icones.entrees_menu(bureau / "b2.txt")] == ["ouvrir", "renommer", None, "mettre_corbeille"]
icones.nouveau_dossier(); attendre()
assert (bureau / "New Folder").is_dir()
# Disposition libre, alignée sur la grille (au choix), retenue d'une fois à l'autre
assert m.cellule(*pos[0], 1280, 800) == pos[0] and m.cellule(pos[0][0] - 130, pos[0][1] + 40, 1280, 800) == (pos[0][0] - 104, m.HAUT)
attendre(.6)
icones.poser({"b2.txt": (400, 300)}); attendre(.6)
def place(nom):
    return dict(zip((p.name for p in icones.elements), icones.positions()))[nom]
# Ctrl+Z après Clean Up : chacun retrouve sa place
placees = icones.positions()
icones.ranger(); attendre(.6); assert icones.positions() != placees
assert min(x for x, _y in icones.positions()) == m.places(1, 1280, 800, True)[0][0] < 100     # rangées à gauche
icones.ranger(); attendre(.6)
class Touche:
    state, keyval = Gdk.ModifierType.CONTROL_MASK, Gdk.KEY_z
assert icones.touche(None, Touche()); attendre(.6); assert icones.positions() == placees
assert icones.avant_rangement is None
# Le fantôme montré pendant un déplacement est la case où l'icône tombe vraiment
icones.choix, icones.prise = {str(bureau / "b2.txt")}, place("b2.txt")
annonce = icones.cases(icones.deplacees(700, 420))["b2.txt"]
icones.annoncer({"b2.txt": annonce})
if os.environ.get("PONTIS_APERCU"):
    attendre(); import cairo
    image = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 800); cr = cairo.Context(image)
    cr.set_source_rgb(.04, .13, .27); cr.paint(); icones.draw(cr); image.write_to_png(os.environ["PONTIS_APERCU"])
icones.poser(icones.deplacees(700, 420)); attendre(.6)
assert place("b2.txt") == annonce
icones.annoncer({})
icones.choix = set()
icones.poser({"b2.txt": (400, 300)}); attendre(.6)
assert place("b2.txt") == m.cellule(400, 300, 1280, 800) and len(set(icones.positions())) == len(icones.elements)
icones.poser({"b10.txt": (400, 300)}); attendre(.6)
assert place("b10.txt") != place("b2.txt")                      # jamais l'un sur l'autre avec la grille
icones.basculer_grille(); icones.poser({"b2.txt": (333, 251)}); attendre(.6)
assert place("b2.txt") == (333, 251) and m.Icones(bureau).poses["b2.txt"] == [1280 - 333, 251]
icones.basculer_grille(); attendre(.6); assert place("b2.txt") == m.cellule(333, 251, 1280, 800)
icones.ranger(); attendre(.6); assert icones.positions() == m.places(len(icones.elements), 1280, 800, True)
# Ouverture : l'icône de départ est notée pour l'animation
os.environ["XDG_RUNTIME_DIR"] = str(perso / "run"); (perso / "run").mkdir()
icones.depart(bureau / "Zoo")
note = (perso / "run/pontis-dock/bureau").read_text()
portrait = Path(note.split()[-1])
assert note.startswith("clic ") and portrait.exists()
# Fermeture : la place suit l'icône, et disparaît si le fichier quitte le bureau
ecrite = Path(f"{portrait}.place")
icones.poser({"Zoo": (400, 300)}); attendre(.6)
assert [float(v) for v in ecrite.read_text().split()][:2] == [place("Zoo")[0] + m.CASE_L / 2, place("Zoo")[1] + 34]
# Comme dans le dock : l'icône quitte sa place pendant le vol, puis revient
temoin = Path(f"{portrait}.vol")
temoin.touch(); attendre(.5); assert icones.en_vol == {str(bureau / "Zoo")}
temoin.unlink(); attendre(.6); assert not icones.en_vol and not icones.retours
(bureau / "Zoo").rename(perso / "Zoo"); attendre(.8)
assert not ecrite.exists()
fonds = chemin.parents[2] / "share/wallpapers/Pontis"
from gi.repository import GdkPixbuf
for nom, teinte in (("clair", 0xffffffff), ("sombre", 0x000000ff)):
    image = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 64, 40); image.fill(teinte)
    image.savev(f"{perso}/{nom}.png", "png", [], [])
assert m.fond_clair(f"{perso}/clair.png") and not m.fond_clair(f"{perso}/sombre.png") and not m.fond_clair("/inexistant")
print("Icônes du bureau : OK")
