#!/usr/bin/python3
"""Teste la visionneuse Pontis. Lancer : xvfb-run -a python3 tests/test-visionneuse.py"""
import importlib.machinery, importlib.util, os, tempfile
from pathlib import Path

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-visionneuse"
spec = importlib.util.spec_from_loader("v", importlib.machinery.SourceFileLoader("v", str(chemin)))
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)

assert v.genre("a.PNG") == "image" and v.genre("b.pdf") == "pdf" and v.genre("c.txt") is None
assert v.zoom_ajuste(2000, 1000, 1000, 1000) == .5            # grande image réduite
assert v.zoom_ajuste(100, 100, 1000, 1000) == 1.0             # petite image non agrandie
assert v.zoom_ajuste(100, 100, 1000, 1000, True) == 10.0      # sauf pour un PDF
assert v.zoom_ajuste(0, 0, 10, 10) == 1.0

d = Path(tempfile.mkdtemp())
import cairo
from gi.repository import GdkPixbuf
for n in ("img10.png", "img2.png", "img1.png"):
    GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 400, 200).savev(str(d / n), "png", [], [])
(d / "notes.txt").write_text("pas une image")
freres, pos = v.voisins(d / "img2.png")
assert [p.name for p in freres] == ["img1.png", "img2.png", "img10.png"] and pos == 1  # ordre naturel, texte ignoré
surface = cairo.PDFSurface(str(d / "doc.pdf"), 595, 842); cr = cairo.Context(surface)
for i in range(3):
    cr.set_source_rgb(0, 0, 0); cr.move_to(50, 80); cr.set_font_size(30); cr.show_text(f"Page {i+1}"); cr.show_page()
surface.finish()

Gtk, Gio, Visionneuse = v.interface()
app = Gtk.Application(application_id="org.pontis.TestVisionneuse", flags=Gio.ApplicationFlags.NON_UNIQUE)
fen = Visionneuse(app, str(d / "img2.png"))
assert fen.type == "image" and fen.position == 1 and "2 sur 3" in fen.etat.get_text(), fen.etat.get_text()
fen.naviguer(1); assert Path(fen.chemin).name == "img10.png"
fen.naviguer(1); assert Path(fen.chemin).name == "img10.png"          # pas de débordement
fen.changer_zoom(2); assert fen.zoom == 2 and not fen.ajuste
fen.pivoter(90); assert fen.taille_naturelle() == (200, 400)
fen.ajuster(); assert fen.ajuste

fen.charger(str(d / "doc.pdf")); assert fen.type == "pdf" and fen.document.get_n_pages() == 3
assert fen.total.get_text() == "/ 3" and not fen.precedent.get_sensitive()
fen.naviguer(1); assert fen.page == 1 and fen.num.get_text() == "2"
fen.aller_page("3"); assert fen.page == 2 and not fen.suivant.get_sensitive()
fen.aller_page("99"); assert fen.page == 2
fen.aller_page("abc"); assert fen.page == 2 and fen.num.get_text() == "3"
fen.charger(str(d / "notes.txt")); assert "Impossible" in fen.etat.get_text() and fen.type == "pdf"  # l'ancien contenu reste

# Rendu réel d'une page PDF dans une image : la page est blanche avec du texte noir
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 595, 842); c = cairo.Context(surf)
c.set_source_rgb(1, 1, 1); c.paint(); fen.document.get_page(0).render(c)
pix = bytes(surf.get_data()); assert pix.count(b"\x00\x00\x00") > 100, "texte non rendu"
print("Visionneuse : OK")
