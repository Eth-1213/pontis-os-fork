#!/usr/bin/python3
"""Corbeille du dock : son mouvement, et un vrai glisser à la souris depuis Fichiers (xvfb-run, xdotool)."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

maison = Path(tempfile.mkdtemp(prefix="pontis-corbeille-"))
os.environ.update(HOME=str(maison), XDG_DATA_HOME=str(maison / ".local/share"),
                  XDG_CONFIG_HOME=str(maison / ".config"), LANG="C.UTF-8", LC_ALL="C.UTF-8")
C = Path(__file__).resolve().parents[1] / "config/includes.chroot"
sys.dont_write_bytecode = True
sys.path.insert(0, str(C / "usr/local/lib/pontis"))

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

import dock_corbeille as dc


def jusqu_au_repos(m, dt=1 / 60):
    images = []
    for _ in range(300):
        encore = m.avancer(dt)
        images.append((m.image(), m.taille()))
        if not encore:
            return images
    raise AssertionError("ne s'arrête jamais")


# viser : le couvercle s'ouvre et elle gonfle ; repartir : elle se referme
m = dc.Mouvement()
assert m.image() == "pontis-corbeille" and m.taille() == 1
m.vise = True
jusqu_au_repos(m)
assert m.image() == "pontis-corbeille-a6" and abs(m.taille() - 1 - dc.GONFLE) < 1e-9
m.vise = False
jusqu_au_repos(m)
assert m.image() == "pontis-corbeille" and m.taille() == 1
# recevoir : les papiers montent, avec un rebond, puis elle reste ouverte et pleine
m.vise = True
jusqu_au_repos(m)
m.recevoir()
images = jusqu_au_repos(m)
assert {"pontis-corbeille-p1", "pontis-corbeille-p3"} <= {n for n, _ in images}
assert max(g for _, g in images[15:]) > 1.1 and m.image() == "pontis-corbeille-pleine" and m.taille() == 1
# vidée : les papiers redescendent d'abord, le couvercle se ferme ensuite
m.pleine = False
noms = [n for n, _ in jusqu_au_repos(m)]
assert noms[-1] == "pontis-corbeille" and "pontis-corbeille-p1" in noms
assert dc.Mouvement(pleine=True).image() == "pontis-corbeille-pleine"

# chaque image existe dans le thème
dossier = C / "usr/share/icons/Pontis/variantes/sombre-turquoise"
for nom in [f"pontis-corbeille{s}" for s in dc.OUVERTURE + dc.PAPIERS]:
    assert (dossier / f"{nom}.png").is_file(), nom

# -- un vrai glisser à la souris
if not shutil.which("xdotool"):
    print("Corbeille : OK (sans xdotool, le glisser à la souris n'est pas essayé)")
    sys.exit(0)

(maison / "a-jeter.txt").write_text("adieu")
(maison / "a-garder.txt").write_text("reste")
assert not dc.corbeille_pleine()

Gtk.IconTheme.get_default().append_search_path(str(dossier))
chargeur = importlib.machinery.SourceFileLoader("fichiers", str(C / "usr/local/bin/pontis-fichiers"))
spec = importlib.util.spec_from_loader("fichiers", chargeur)
f = importlib.util.module_from_spec(spec)
chargeur.exec_module(f)

app = Gtk.Application(application_id="org.pontis.EssaiCorbeille", flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register(None)
fen = f.Fichiers(app, maison)
fen.resize(800, 500)
fen.move(0, 0)
corbeille = dc.Corbeille()
dock = Gtk.Window()
bouton = Gtk.Button()
bouton.add(corbeille.creer(96))
corbeille.cible(bouton)
dock.add(bouton)
dock.move(900, 300)
dock.show_all()


def attendre(secondes):
    boucle = GLib.MainLoop()
    GLib.timeout_add(int(secondes * 1000), boucle.quit)
    boucle.run()


def souris(*args):
    subprocess.run(["xdotool", *args], check=True)
    attendre(.08)


def sur_ecran(widget, x, y):
    px, py = widget.translate_coordinates(widget.get_toplevel(), int(x), int(y))
    _, ox, oy = widget.get_toplevel().get_window().get_origin()
    return ox + px, oy + py


def centre(widget):
    a = widget.get_allocation()
    return sur_ecran(widget, a.width / 2, a.height / 2)


attendre(.8)
victime = str(maison / "a-jeter.txt")
zx, zy, zl, zh = fen.toile.zones[victime]
depart = sur_ecran(fen.toile, zx + zl / 2, zy + zh / 3)
arrivee = centre(bouton)
souris("mousemove", str(depart[0]), str(depart[1]))
souris("mousedown", "1")
for i in range(1, 13):
    souris("mousemove", str(depart[0] + (arrivee[0] - depart[0]) * i // 12), str(depart[1] + (arrivee[1] - depart[1]) * i // 12))
souris("mousemove", str(arrivee[0] + 3), str(arrivee[1] + 2))
attendre(.4)
assert fen.glisse and fen.glisse.get("systeme"), "le glisser doit sortir de la fenêtre"
assert corbeille.mouvement.vise, "la corbeille doit s'ouvrir quand on la vise"
souris("mouseup", "1")
attendre(1.2)
assert not Path(victime).exists() and (maison / "a-garder.txt").exists(), "le fichier lâché doit partir, lui seul"
assert (maison / ".local/share/Trash/files/a-jeter.txt").read_text() == "adieu"
assert fen.glisse is None and victime not in [e.chemin for e in fen.elements]
assert corbeille.mouvement.pleine and corbeille.mouvement.image() == "pontis-corbeille-pleine"

# lâché nulle part : rien ne bouge
reste = str(maison / "a-garder.txt")
zx, zy, zl, zh = fen.toile.zones[reste]
depart = sur_ecran(fen.toile, zx + zl / 2, zy + zh / 3)
souris("mousemove", str(depart[0]), str(depart[1]))
souris("mousedown", "1")
for x, y in ((depart[0] + 40, depart[1] + 40), (850, 650), (1000, 700)):
    souris("mousemove", str(x), str(y))
souris("mouseup", "1")
attendre(1)
assert Path(reste).exists() and fen.glisse is None

fen.arreter()
shutil.rmtree(maison, ignore_errors=True)
print("Corbeille : OK")
