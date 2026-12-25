"""Images de l'installateur : le logo Pontis et la photo du pont. python3.12 artwork/installateur/generer.py"""
import math
from pathlib import Path
import cairo

R = Path(__file__).resolve().parents[2]
SORTIE = R / "config/includes.chroot/etc/calamares/branding/pontis"
PHOTO = R / "config/includes.chroot/usr/share/wallpapers/Pontis/pont.png"      # la photo entière


def arrondi(c, x, y, w, h, r):
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    c.close_path()


def logo():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 256, 256)
    c = cairo.Context(s)
    c.scale(2.56, 2.56)
    arrondi(c, 2, 2, 96, 96, 22)
    c.set_source_rgb(46 / 255, 196 / 255, 182 / 255)
    c.fill()
    c.translate(50, 50); c.scale(.82, .82); c.translate(-50, -51.5)
    c.set_source_rgb(1, 1, 1)
    c.set_line_width(8)
    c.move_to(23, 86); c.line_to(23, 17); c.line_to(54, 17)
    c.arc(54, 40, 23, -math.pi / 2, math.pi / 2)
    c.line_to(48, 63)
    c.arc(48, 52, 11, math.pi / 2, 3 * math.pi / 2)
    c.line_to(63, 41)
    c.stroke()
    s.write_to_png(str(SORTIE / "logo.png"))


def pont(nom, w, h, cadrage):
    photo = cairo.ImageSurface.create_from_png(str(PHOTO))
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    arrondi(c, 0, 0, w, h, 24)
    c.clip()
    e = max(w / photo.get_width(), h / photo.get_height())
    c.scale(e, e)
    c.set_source_surface(photo, (w / e - photo.get_width()) / 2, (h / e - photo.get_height()) * cadrage)      # petit : on garde le haut des tours
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    s.write_to_png(str(SORTIE / nom))


if __name__ == "__main__":
    logo()
    pont("accueil.png", 960, 440, .15)
    pont("diapo.png", 960, 540, .15)
