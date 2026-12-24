"""Icônes de l'application Fichiers : symboles, dossiers, pages de fichiers et vignettes."""
import colorsys
import math
from pathlib import Path
import re

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
import cairo
from gi.repository import Gdk, GdkPixbuf, GLib, Pango, PangoCairo

ICONES = Path(__file__).resolve().parents[2] / "share/pontis/fichiers"
_cache = {}


def rvb(couleur):
    return tuple(int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5))


def nuance(couleur, clarte):
    """Même teinte, plus claire (clarte > 0) ou plus foncée (< 0)."""
    cible = 1 if clarte > 0 else 0
    return "#" + "".join(f"{round((c + (cible - c) * abs(clarte)) * 255):02x}" for c in rvb(couleur))


def pixbuf_svg(svg, largeur, hauteur):
    charge = GdkPixbuf.PixbufLoader.new_with_type("svg")
    charge.set_size(round(largeur), round(hauteur))
    charge.write(svg.encode())
    charge.close()
    return charge.get_pixbuf()


def surface_svg(svg, largeur, hauteur, echelle=1):
    image = pixbuf_svg(svg, largeur * echelle, hauteur * echelle)
    return Gdk.cairo_surface_create_from_pixbuf(image, echelle, None)


def _centrage(nom):
    """Décalage (en fraction de la case) entre le milieu du dessin et le milieu de sa case."""
    cle = ("c", nom)
    if cle not in _cache:
        tete, reste = _lire_svg(nom, "#000000")
        image = pixbuf_svg(f'{tete} width="112" height="112">{reste}', 112, 112)
        points, pas, n = image.get_pixels(), image.get_rowstride(), image.get_n_channels()
        pleins = [(x, y) for y in range(112) for x in range(112) if points[y * pas + x * n + 3] > 40]
        xs, ys = [p[0] for p in pleins], [p[1] for p in pleins]
        _cache[cle] = ((min(xs) + max(xs) + 1) / 224 - .5, (min(ys) + max(ys) + 1) / 224 - .5)
    return _cache[cle]


def _symbole_svg(nom, couleur):
    """Le symbole, sa case recalée pour que le dessin soit exactement au milieu."""
    tete, reste = _lire_svg(nom, couleur)
    dx, dy = _centrage(nom)
    x, y, l, h = map(float, re.search(r'viewBox="([^"]*)"', tete).group(1).split())
    tete = re.sub(r'viewBox="[^"]*"', f'viewBox="{x + dx * l:.3f} {y + dy * h:.3f} {l:g} {h:g}"', tete)
    return tete, reste


def _lire_svg(nom, couleur):
    texte = (ICONES / f"{nom}.svg").read_text()
    texte = texte[texte.index("<svg"):]
    tete, reste = texte.split(">", 1)
    tete = re.sub(r'\s(width|height|class)="[^"]*"', "", tete)
    reste = reste.replace("currentColor", couleur)
    if 'stroke="currentColor"' in tete:          # Lucide : un trait
        tete = tete.replace('stroke-width="2"', 'stroke-width="1.75"')
    elif "fill=" not in tete:                    # Framework7 : sans couleur à la racine
        tete += f' fill="{couleur}"'
    return tete.replace("currentColor", couleur), reste


def symbole(nom, couleur, taille=18, echelle=1):
    """Taille paire conseillée : une taille impaire décale le dessin d’un demi-point."""
    cle = ("s", nom, couleur, taille, echelle)
    if cle not in _cache:
        tete, reste = _symbole_svg(nom, couleur)
        _cache[cle] = surface_svg(f'{tete} width="{taille}" height="{taille}">{reste}', taille, taille, echelle)
    return _cache[cle]


EMBLEMES = {"desktop": "desktopcomputer", "documents": "doc_text_fill", "download": "arrow_down_circle_fill",
            "pictures": "photo_fill", "music": "music_note_2", "videos": "play_rectangle_fill"}


def dossier(accent, embleme="", echelle=1):
    """Dossier 86 × 72, couleur d'accent, avec son symbole en relief."""
    cle = ("d", accent, embleme, echelle)
    if cle not in _cache:
        dos, devant = (nuance(accent, -.17), nuance(accent, -.33)), (nuance(accent, .3), nuance(accent, -.07))
        marque = ""
        if embleme in EMBLEMES:
            for couleur, decalage in (("#ffffff", 1.4), (nuance(accent, -.35), 0)):
                tete, reste = _symbole_svg(EMBLEMES[embleme], couleur)
                opacite = ' opacity=".4"' if decalage else ""
                marque += f'<g{opacite}>{tete} x="39" y="{39 + decalage}" width="42" height="42">{reste}</g>'
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="86" height="72" viewBox="0 0 120 100">
<defs><linearGradient id="d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{dos[0]}"/><stop offset="1" stop-color="{dos[1]}"/></linearGradient>
<linearGradient id="e" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{nuance(accent, .38)}"/><stop offset=".12" stop-color="{devant[0]}"/><stop offset="1" stop-color="{devant[1]}"/></linearGradient></defs>
<path d="M6 17c0-6 4-10 10-10h25c4 0 6 1 9 4l4 4c2 2 4 3 7 3h43c6 0 10 4 10 10v54c0 6-4 10-10 10H16c-6 0-10-4-10-10z" fill="url(#d)"/>
<rect x="6" y="28" width="108" height="66" rx="10" fill="url(#e)"/>
<path d="M14 29.2h92" stroke="#ffffff" stroke-opacity=".6" stroke-width="1.6" stroke-linecap="round"/>{marque}</svg>'''
        _cache[cle] = surface_svg(svg, 86, 72, echelle)
    return _cache[cle]


ETIQUETTES = {"pdf": "#e5484d", "mp3": "#2ec4b6", "zip": "#c98a2b"}


def page(etiquette, couleur, motif, echelle=1):
    """Page blanche 60 × 76 au coin plié ; motif : « lignes », « note », « zip » ou rien."""
    cle = ("p", etiquette, couleur, motif, echelle)
    if cle not in _cache:
        deco = ""
        if motif == "lignes":
            deco = '<path d="M15 34h34M15 42h34M15 50h24" stroke="#c7c7cc" stroke-width="3" stroke-linecap="round"/>'
        elif motif == "note":
            deco = (f'<path d="M27 50V31l16-4v19" stroke="{couleur}" stroke-width="3.4" fill="none" stroke-linejoin="round"/>'
                    f'<circle cx="23" cy="50" r="5" fill="{couleur}"/><circle cx="39" cy="46" r="5" fill="{couleur}"/>')
        elif motif == "zip":
            deco = "".join(f'<rect x="{30 if j % 2 else 34}" y="{6 + j * 6}" width="4" height="4" rx="1" fill="#c7c7cc"/>'
                           for j in range(8))
        bas = ""
        if etiquette:
            bas = (f'<rect x="12" y="60" width="40" height="13" rx="4" fill="{couleur}"/><text x="32" y="69.6" '
                   f'text-anchor="middle" font-family="Inter,sans-serif" font-size="9.5" font-weight="700" fill="#fff">'
                   f'{GLib.markup_escape_text(etiquette)}</text>')
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="60" height="76" viewBox="0 0 64 82">
<path d="M9 1h32l22 22v51c0 4-3 7-8 7H9c-5 0-8-3-8-7V8c0-4 3-7 8-7z" fill="#fff" stroke="#000" stroke-opacity=".16"/>
<path d="M41 1v15c0 4 3 7 7 7h15z" fill="#e9e9ee"/>{deco}{bas}</svg>'''
        _cache[cle] = surface_svg(svg, 60, 76, echelle)
    return _cache[cle]


def rectangle(cr, x, y, l, h, r):
    r = max(0, min(r, l / 2, h / 2))
    cr.new_sub_path()
    cr.arc(x + l - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + l - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def plein(cr, couleur, x, y, l, h, r, alpha=1):
    cr.set_source_rgba(*rvb(couleur), alpha)
    rectangle(cr, x, y, l, h, r)
    cr.fill()


def texte(cr, chaine, x, y, largeur, couleur, taille=13.5, alpha=1, gras=False, alignement="gauche", lignes=1):
    """Écrit une chaîne coupée à la largeur donnée ; renvoie (largeur, hauteur) réellement occupées."""
    mise = PangoCairo.create_layout(cr)
    police = Pango.FontDescription("Inter")
    police.set_absolute_size(taille * Pango.SCALE)
    if gras:
        police.set_weight(Pango.Weight.SEMIBOLD)
    mise.set_font_description(police)
    mise.set_text(chaine, -1)
    mise.set_width(int(largeur * Pango.SCALE))
    mise.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    mise.set_height(-lignes)
    mise.set_wrap(Pango.WrapMode.WORD_CHAR)
    mise.set_alignment({"gauche": Pango.Alignment.LEFT, "centre": Pango.Alignment.CENTER,
                        "droite": Pango.Alignment.RIGHT}[alignement])
    cr.set_source_rgba(*rvb(couleur), alpha)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, mise)
    _, logique = mise.get_pixel_extents()
    return logique.width, logique.height


def peindre(cr, surface, cx, cy, taille=1, alpha=1, angle=0, ombre=0):
    """Peint une surface centrée en (cx, cy), agrandie, tournée (degrés) et avec une ombre douce."""
    ex, ey = surface.get_device_scale()
    l, h = surface.get_width() / ex, surface.get_height() / ey
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(math.radians(angle))
    cr.scale(taille, taille)
    if ombre:
        for dy, a in ((3, .10), (7, .07)):
            cr.set_source_rgba(0, 0, 0, a * alpha * ombre)
            cr.mask_surface(surface, -l / 2, -h / 2 + dy)
    cr.set_source_surface(surface, -l / 2, -h / 2)
    cr.paint_with_alpha(alpha)
    cr.restore()


def miniature(chemin, largeur, hauteur, echelle=1):
    """Vignette d'une image, coins arrondis ; None si le fichier n'est pas lisible."""
    try:
        image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(chemin), largeur * echelle, hauteur * echelle, True)
    except GLib.Error:
        return None
    image = image.apply_embedded_orientation()
    l, h = image.get_width(), image.get_height()
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, l, h)
    cr = cairo.Context(surface)
    rectangle(cr, 0, 0, l, h, 6 * echelle)
    cr.clip()
    Gdk.cairo_set_source_pixbuf(cr, image, 0, 0)
    cr.paint()
    surface.set_device_scale(echelle, echelle)
    return surface


def teinte_dossier(accent):
    """Couleur d'accent assez lumineuse pour servir de fond sous un texte sombre."""
    t, lum, s = colorsys.rgb_to_hls(*rvb(accent))
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(t, max(lum, .45), s))
