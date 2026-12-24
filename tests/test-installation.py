"""Page « Installer » du démarrage sur clé : images, ordre des boutons, rien avant la fin de l'animation."""
import importlib.machinery, importlib.util, os, sys, time
from pathlib import Path

racine = Path(__file__).resolve().parent.parent / "config/includes.chroot"
os.environ["PONTIS_THEME"] = str(racine / "usr/share/plymouth/themes/pontis")
os.environ["PONTIS_IMAGES"] = str(racine / "usr/share/pontis/installation")
charge = importlib.machinery.SourceFileLoader("installation", str(racine / "usr/local/bin/pontis-installation"))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("installation", charge))
charge.exec_module(m)
from gi.repository import Gtk

lancees = []


class Faux:
    def __init__(self, commande):
        lancees.append(commande)
        self.code = None

    def poll(self):
        return self.code


m.subprocess.Popen = Faux
page = m.Page()
fenetre = m.fenetre_de_fond(page)
fenetre.resize(1280, 800)
fenetre.show_all()
assert len(page.film) == 72 + 55 and all("/b" in c or "/c" in c for c, _ in page.film)
assert all(Path(chemin).is_file() for chemin, _ in page.film)


def tourner(secondes):
    fin = time.time() + secondes
    while time.time() < fin:
        Gtk.main_iteration_do(False)
        time.sleep(.005)


def centre(nom):
    k, dx, dy = page.repere()
    a, b, c, d = m.ZONES[nom]
    return dx + k * (a + c) / 2, dy + k * (b + d) / 2


tourner(1)
assert not page.prete and page.bouton(*centre("installer")) is None and not page.agir("installer") and not lancees
tourner(5)
assert page.prete
for nom in m.ZONES:
    assert page.bouton(*centre(nom)) == nom
assert page.agir("installer") and lancees == [["pontis-installateur"]]
assert page.bouton(*centre("eteindre")) is None and not page.agir("eteindre")        # installateur ouvert
page.installateur.code = 0
assert page.agir("redemarrer") and lancees[-1] == ["systemctl", "reboot"]
for surface in (page.image(len(page.film) - 1)[0],):
    assert (surface.get_width(), surface.get_height()) == (720, 630)
if len(sys.argv) > 1:
    a = page.get_allocation()
    import cairo
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, a.width, a.height)
    page.survol = "installer"
    page.dessine(page, cairo.Context(s))
    s.write_to_png(sys.argv[1])
print("installation : ok")
