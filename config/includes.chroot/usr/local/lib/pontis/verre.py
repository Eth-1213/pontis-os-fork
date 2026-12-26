"""Le verre, partout pareil : un flou sous un voile, comme le champ du mot de passe de la connexion. Texte blanc.

Hors des applications (barre, dock, notifications…), c'est le fond d'écran qui est flouté. Dans une application
(menus, cartes), c'est son propre contenu : elle se redessine à part, sans capture de l'écran. GPL-3.0."""
import os
import re
from pathlib import Path

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

from fonds import du_theme  # noqa: E402

PAS = 8                                  # la photo floutée est calculée huit fois plus petite
VOILES = ((1, .36),)                     # thème clair : un voile blanc sur la photo de nuit ; texte blanc
VOILES_REEL = ((0, .38),)                # idem quand le flou est réel (Wayfire) : c'est le jour qu'on voit dessous
VOILES_SOMBRES = ((0, .48), (1, .10))    # thème sombre : le verre du mot de passe, en plus foncé
VOILES_DEDANS = ((0, .30), (1, .66))     # thème clair, sur le contenu blanc d'une application : texte noir
DEFAUT = "/usr/share/wallpapers/Pontis/pont.png"
DESSINS = Path("/usr/share/pontis/barre")
if not DESSINS.is_dir():                 # depuis le dépôt, pendant les essais
    DESSINS = Path(__file__).resolve().parents[3] / "share/pontis/barre"
_photos, _menus = {}, Gtk.CssProvider()


def reel():
    """Le gestionnaire de fenêtres floute lui-même (Wayfire) : on ne pose que les voiles, sans photo."""
    return os.environ.get("PONTIS_FLOU") == "reel"


def _config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pontis"


def sombre():
    return not (_config() / "light").exists()


def accent():
    try:
        trouve = re.search(r"@define-color\s+accent\s+(#[0-9a-fA-F]{6})", (_config() / "pulsar.css").read_text())
    except OSError:
        trouve = None
    return trouve.group(1) if trouve else "#2ec4b6"


def fond_actuel():
    try:
        choix = (_config() / "fond").read_text().strip()
    except OSError:
        choix = ""
    return du_theme(choix if choix and os.path.isfile(choix) else DEFAUT)


def photo_floue(chemin, largeur, hauteur):
    """Le fond d'écran cadré comme à l'écran, très flouté. Gardé en mémoire : le calcul prend un moment."""
    if reel():
        return None
    chemin = du_theme(str(chemin), True)         # le verre reprend les lumières de la photo de nuit
    l, h = max(1, largeur // PAS), max(1, hauteur // PAS)
    cle = (str(chemin), l, h)
    if cle in _photos:
        return _photos[cle]
    try:
        p = GdkPixbuf.Pixbuf.new_from_file(str(chemin))
    except GLib.Error:
        return None
    e = max(l / p.get_width(), h / p.get_height())
    tl, th = max(l, round(p.get_width() * e)), max(h, round(p.get_height() * e))
    p = p.scale_simple(tl, th, GdkPixbuf.InterpType.BILINEAR).new_subpixbuf((tl - l) // 2, (th - h) // 2, l, h)
    octets, rang, canaux = p.get_pixels(), p.get_rowstride(), p.get_n_channels()
    plans = [[[octets[y * rang + x * canaux + c] for x in range(l)] for y in range(h)] for c in range(3)]

    def moyenne(ligne):                  # chaque point avec ses deux voisins
        g = [ligne[0]] + ligne[:-1]
        d = ligne[1:] + [ligne[-1]]
        return [(a + b + c) / 3 for a, b, c in zip(g, ligne, d)]
    for i, plan in enumerate(plans):
        for _ in range(4):
            plan = [moyenne(ligne) for ligne in plan]
            plan = [list(ligne) for ligne in zip(*[moyenne(list(colonne)) for colonne in zip(*plan)])]
        plans[i] = plan
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, l, h)
    cible, pas = surface.get_data(), surface.get_stride()
    for y in range(h):
        for x in range(l):
            r, v, b = (int(plan[y][x]) for plan in plans)
            cible[y * pas + x * 4:y * pas + x * 4 + 4] = bytes((b, v, r, 255))
    surface.mark_dirty()
    if len(_photos) > 4:
        _photos.clear()
    _photos[cle] = surface
    return surface


def ecran():
    affichage = Gdk.Display.get_default()
    g = (affichage.get_primary_monitor() or affichage.get_monitor(0)).get_geometry()
    return g.width, g.height


def fond_ecran():
    """Le fond d'écran flouté, à la taille de l'écran."""
    return photo_floue(fond_actuel(), *ecran())


def contenu_flou(widget):
    """Ce que l'application affiche, redessiné à part puis flouté."""
    l, h = max(PAS * 2, widget.get_allocated_width()), max(PAS * 2, widget.get_allocated_height())
    image = cairo.ImageSurface(cairo.FORMAT_ARGB32, l, h)
    widget.draw(cairo.Context(image))
    p = Gdk.pixbuf_get_from_surface(image, 0, 0, l, h)
    lisse = GdkPixbuf.InterpType.BILINEAR
    pl, ph = l // PAS, h // PAS
    p = p.scale_simple(pl, ph, lisse)
    p = p.scale_simple(max(1, pl // 2), max(1, ph // 2), lisse).scale_simple(pl, ph, lisse)
    return Gdk.cairo_surface_create_from_pixbuf(p, 1, None)


def rectangle(cr, x, y, l, h, r):
    cr.new_sub_path()
    for cx, cy, a in ((x + l - r, y + r, -1), (x + l - r, y + h - r, 0), (x + r, y + h - r, 1), (x + r, y + r, 2)):
        cr.arc(cx, cy, r, a * 1.5707963, (a + 1) * 1.5707963)
    cr.close_path()


def plaque(cr, flou, x, y, l, h, r, nuit=None, dedans=False):
    """La plaque de verre de l × h à l'origine ; x, y : sa place dans l'image floutée."""
    cr.save()
    rectangle(cr, 0, 0, l, h, r)
    cr.clip()
    if flou:
        cr.save()
        cr.translate(-x, -y)
        cr.scale(PAS, PAS)
        cr.set_source_surface(flou, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_BILINEAR)
        cr.get_source().set_extend(cairo.EXTEND_PAD)
        cr.paint()
        cr.restore()
    jour = VOILES_DEDANS if dedans else VOILES_REEL if reel() else VOILES
    for gris, force in VOILES_SOMBRES if (sombre() if nuit is None else nuit) else jour:
        cr.set_source_rgba(gris, gris, gris, force)
        cr.paint()
    cr.restore()
    reflet(cr, 0, 0, l, h, r)


def reflet(cr, x, y, l, h, r, force=1.0):
    """Le fin trait de verre : la lumière entre en haut à gauche et ressort en bas à droite."""
    if l < 4 or h < 4:
        return
    teintes = cairo.LinearGradient(0, 0, 2, 0)          # 0 : coin haut gauche ; 2 : coin bas droit
    for place, clarte in ((0, .67), (.375, .41), (.75, .05), (1.4, .05), (1.7, .23), (2, .39)):
        teintes.add_color_stop_rgba(place / 2, 1, 1, 1, clarte * force)
    teintes.set_matrix(cairo.Matrix(1 / l, 0, 1 / h, 1, 0, 0))
    cr.save()
    cr.translate(x, y)
    cr.translate(.65, .65)
    rectangle(cr, 0, 0, l - 1.3, h - 1.3, max(0, r - .65))
    cr.set_source(teintes)
    cr.set_line_width(1.2)
    cr.stroke()
    cr.restore()


CSS_FENETRE = """
window.fen-pontis, window.fen-pontis.background { border-radius: 0 0 22px 22px; }
window.fen-pontis decoration { border-radius: 22px; box-shadow: 0 10px 34px rgba(0,0,0,.45); }
window.fen-pontis headerbar { background: FOND; color: ENCRE; border: none; box-shadow: none; border-radius: 22px 22px 0 0; padding: 6px 10px; }
window.fen-pontis headerbar button.titlebutton { min-width: 30px; min-height: 30px; padding: 0; margin: 4px 0; border-radius: 15px; }
window.fen-pontis headerbar .title { color: ENCRE; text-shadow: none; }
window.fen-pontis.maximized, window.fen-pontis.maximized decoration, window.fen-pontis.maximized headerbar { border-radius: 0; }
"""
_fenetres = Gtk.CssProvider()


def fenetre(win, habiller=True):
    """Une fenêtre comme Fichiers : coins ronds, barre de titre fondue et trait de verre par-dessus.

    habiller=False : la fenêtre a déjà ses coins (Fichiers), on n'ajoute que le trait."""
    fond, encre = ("#1d1d1e", "#ffffff") if sombre() else ("#ffffff", "#000000")
    _fenetres.load_from_data(CSS_FENETRE.replace("FOND", fond).replace("ENCRE", encre).encode())
    Gtk.StyleContext.add_provider_for_screen(win.get_screen(), _fenetres, 900)
    if habiller:
        win.get_style_context().add_class("fen-pontis")

    def trait(w, cr):
        if w.is_maximized():
            return False
        # La fenêtre compte aussi son ombre : le bord visible est celui de la barre de titre et du contenu.
        zones = [z.get_allocation() for z in (w.get_titlebar(), w.get_child()) if z and z.get_visible()]
        if zones:
            x, y = min(a.x for a in zones), min(a.y for a in zones)
            reflet(cr, x, y, max(a.x + a.width for a in zones) - x, max(a.y + a.height for a in zones) - y, 22)
        return False
    win.connect_after("draw", trait)


CSS_MENU = """
.verre-fond, .verre-fond decoration { background: transparent; border: none; box-shadow: none; margin: 0; padding: 0; }
menu.verre-menu { background: transparent; border: none; box-shadow: none; border-radius: 22px; padding: 8px; }
menu.verre-menu menuitem { border-radius: 11px; border: none; padding: 7px 14px 7px 10px; min-width: 190px; color: #ffffff; }
menu.verre-menu menuitem label, menu.verre-menu menuitem arrow { color: #ffffff; text-shadow: none; }
menu.verre-menu menuitem label { font-family: Inter, sans-serif; font-size: 13.5px; font-weight: 500; }
menu.verre-menu menuitem:hover { background: ACCENT; color: #000000; }
menu.verre-menu menuitem:hover label, menu.verre-menu menuitem:hover arrow { color: #000000; }
menu.verre-menu menuitem:disabled label { opacity: .4; }
menu.verre-menu separator { background: alpha(white,.18); min-height: 1px; margin: 6px 12px; }
menu.verre-menu.jour menuitem, menu.verre-menu.jour menuitem label, menu.verre-menu.jour menuitem arrow { color: #000000; }
menu.verre-menu.jour separator { background: alpha(black,.14); }
"""


def decalage_sous_souris(fenetre):
    """La place, dans la fenêtre, de la zone cliquée : sous Wayland la position d'un menu est comptée depuis elle."""
    affichage = Gdk.Display.get_default()
    zone = affichage.get_default_seat().get_pointer().get_window_at_position()[0]
    haut, x, y = fenetre.get_window(), 0, 0
    while zone and haut and zone != haut:
        px, py = zone.get_position()
        x, y, zone = x + px, y + py, zone.get_parent()
    return (x, y) if zone == haut else (0, 0)


def symbole(nom, taille=17):
    """Une icône pleine (Phosphor) dans la couleur du texte de sa rangée : blanche, noire au survol."""
    zone = Gtk.DrawingArea(valign=Gtk.Align.CENTER)
    zone.set_size_request(taille, taille)
    if not nom:
        return zone
    cache = {}

    def peindre(w, cr):
        echelle = w.get_scale_factor()
        if echelle not in cache:
            t = taille * echelle
            svg = (DESSINS / f"{nom}.svg").read_text().replace("<svg ", f'<svg width="{t}" height="{t}" ', 1)
            lecteur = GdkPixbuf.PixbufLoader()
            lecteur.write(svg.encode())
            lecteur.close()
            cache[echelle] = Gdk.cairo_surface_create_from_pixbuf(lecteur.get_pixbuf(), echelle, None)
        etat = w.get_state_flags()
        couleur = w.get_style_context().get_color(etat)
        alpha = .4 if etat & Gtk.StateFlags.INSENSITIVE else 1
        cr.set_source_rgba(couleur.red, couleur.green, couleur.blue, alpha)
        cr.mask_surface(cache[echelle], 0, 0)
        return False
    zone.connect("draw", peindre)
    return zone


def ligne_menu(texte, icone=None, fin=None):
    """Une rangée de menu : petite icône, texte, et à droite un raccourci ou une coche (fin)."""
    ligne, boite = Gtk.MenuItem(), Gtk.Box(spacing=10)
    boite.pack_start(symbole(icone), False, False, 0)
    boite.pack_start(Gtk.Label(label=texte, xalign=0), True, True, 0)
    if fin:
        r = Gtk.Label(label=fin)
        r.set_opacity(.55)
        boite.pack_end(r, False, False, 0)
    ligne.add(boite)
    return ligne


def habiller_menu(menu, fenetre=None):
    """Met un Gtk.Menu en verre. `fenetre` : l'application sous le menu ; sans elle, c'est le fond d'écran."""
    _menus.load_from_data(CSS_MENU.replace("ACCENT", accent()).encode())
    haut = menu.get_toplevel()
    Gtk.StyleContext.add_provider_for_screen(haut.get_screen(), _menus, 900)     # passe avant les styles des applis
    haut.get_style_context().add_class("verre-fond")
    menu.set_reserve_toggle_size(False)                      # pas de vide à gauche des icônes
    menu.get_style_context().add_class("verre-menu")
    if fenetre and not sombre():
        menu.get_style_context().add_class("jour")
    visuel = haut.get_screen().get_rgba_visual()
    if visuel and not haut.get_realized():
        haut.set_visual(visuel)
    flou = None if reel() else contenu_flou(fenetre) if fenetre else fond_ecran()
    ax, ay = decalage_sous_souris(fenetre) if fenetre and flou else (0, 0)

    def dessiner(m, cr):
        ici = m.get_toplevel().get_window()
        x, y = ici.get_origin()[1:] if ici else (0, 0)          # là où le menu a vraiment été posé
        if fenetre and fenetre.get_window():
            fx, fy = fenetre.get_window().get_origin()[1:]
            x, y = x - fx + ax, y - fy + ay
        plaque(cr, flou, x, y, m.get_allocated_width(), m.get_allocated_height(), 18, dedans=bool(fenetre))
        return False
    menu.connect("draw", dessiner)
