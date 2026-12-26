"""Le verre, partout pareil : un flou sous un voile, comme le champ du mot de passe de la connexion. Texte blanc.

Hors des applications (barre, dock, notifications…), c'est le fond d'écran qui est flouté. Dans une application
(menus, cartes), c'est son propre contenu : elle se redessine à part, sans capture de l'écran. GPL-3.0."""
import os
import re
import time
from pathlib import Path

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, GObject, Gtk  # noqa: E402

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


def clavier_mac(racine="/"):
    """Détecté tout seul : puce Apple (même dans UTM), machine Apple, ou clavier Apple branché."""
    def lire(chemin):
        try:
            return (Path(racine) / chemin).read_text(errors="replace")
        except OSError:
            return ""
    if re.search(r"CPU implementer\s*:\s*0x61\b", lire("proc/cpuinfo")):
        return True
    if lire("sys/class/dmi/id/sys_vendor").startswith("Apple"):
        return True
    return any("Vendor=05ac" in bloc and re.search(r"Handlers=.*\bkbd\b", bloc) and "keyboard" in bloc.lower()
               for bloc in lire("proc/bus/input/devices").split("\n\n"))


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
menu.verre-menu menuitem { border-radius: 11px; border: none; padding: 7px 14px 7px 10px; min-height: 22px; min-width: 190px; color: #ffffff; }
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
        r = Gtk.Box(spacing=4)
        if fin.startswith("⊞ "):                        # la touche dessinée : Windows, ou Commande sur Mac
            touche = ("touche-commande", 12) if clavier_mac() else ("touche-windows", 11)
            r.pack_start(symbole(*touche), False, False, 0)
            fin = fin[2:]
        r.pack_start(Gtk.Label(label=fin), False, False, 0)
        r.set_opacity(.55)
        boite.pack_end(r, False, False, 0)
    ligne.add(boite)
    return ligne


# ---------------- « Mise au point » : on arrive de plus grand et flou, on repart pareil ----------------
OUVERTURE, FERMETURE = .34, .22          # secondes


def animations():
    reglages = Gtk.Settings.get_default()
    return bool(reglages and reglages.get_property("gtk-enable-animations"))


class Interrupteur(Gtk.Switch):
    """L'interrupteur de Pontis : bouton blanc allongé, qui s'étire en glissant. Le même partout."""
    LARGEUR, HAUTEUR, DUREE = 56, 26, .42

    def __init__(self, **options):
        super().__init__(**options)
        self.place = 1.0 if self.get_active() else 0.0       # 0 : éteint, 1 : allumé
        self.de, self.quand, self.suivi = self.place, None, 0
        self.connect("notify::active", self.partir)

    def partir(self, *_):
        if not animations() or not self.get_mapped():
            self.quand, self.place = None, 1.0 if self.get_active() else 0.0
            return self.queue_draw()
        self.de, self.quand = self.place, time.monotonic()
        if not self.suivi:
            self.suivi = self.add_tick_callback(self.avancer)

    def reprendre(self, autre):
        """Une fenêtre redessinée en plein mouvement : le nouvel interrupteur le finit."""
        if autre:
            self.de, self.quand, self.place = autre
            if not self.suivi:
                self.suivi = self.add_tick_callback(self.avancer)

    def mouvement(self):
        return (self.de, self.quand, self.place) if self.quand else None

    def avancer(self, *_):
        if self.quand is None:
            self.suivi = 0
            return False
        lenteur = float(os.environ.get("PONTIS_LENTEUR") or 1)
        p = min(1.0, (time.monotonic() - self.quand) / (self.DUREE * lenteur))
        e = 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
        but = 1.0 if self.get_active() else 0.0
        self.place = self.de + (but - self.de) * e
        self.queue_draw()
        if p < 1:
            return True
        self.quand, self.suivi = None, 0
        return False

    def do_get_preferred_width(self):
        return self.LARGEUR, self.LARGEUR

    def do_get_preferred_height(self):
        return self.HAUTEUR, self.HAUTEUR

    def do_draw(self, cr):
        x = (self.get_allocated_width() - self.LARGEUR) / 2
        y = (self.get_allocated_height() - self.HAUTEUR) / 2
        if not self.quand:
            self.place = 1.0 if self.get_active() else 0.0
        v, allume = self.place, Gdk.RGBA()
        allume.parse(accent())
        eteint = (.30, .337, .388)
        opacite = 1 if self.is_sensitive() else .45
        rectangle(cr, x, y, self.LARGEUR, self.HAUTEUR, self.HAUTEUR / 2)
        cr.set_source_rgba(*(a + (b - a) * v for a, b in zip(eteint, (allume.red, allume.green, allume.blue))), opacite)
        cr.fill()
        # le bouton s'étire et s'affine au milieu de sa course
        elan = 1 - abs(2 * v - 1) if self.quand else 0
        gauche, droite = 2 + 18 * v, 36 + 18 * v
        if self.get_active():
            gauche, droite = gauche - 7 * elan, droite + 5 * elan
        else:
            gauche, droite = gauche - 5 * elan, droite + 7 * elan
        gauche, droite = max(2, gauche), min(self.LARGEUR - 2, droite)
        h = 22 - 4 * elan
        for marge, ombre in ((2, .07), (1, .13)):
            rectangle(cr, x + gauche - marge, y + (self.HAUTEUR - h) / 2 - marge + 1.5,
                      droite - gauche + 2 * marge, h + 2 * marge, h / 2 + marge)
            cr.set_source_rgba(0, 0, 0, ombre * opacite)
            cr.fill()
        rectangle(cr, x + gauche, y + (self.HAUTEUR - h) / 2, droite - gauche, h, h / 2)
        cr.set_source_rgba(1, 1, 1, opacite)
        cr.fill()
        if self.has_visible_focus():
            rectangle(cr, x - 2, y - 2, self.LARGEUR + 4, self.HAUTEUR + 4, self.HAUTEUR / 2 + 2)
            cr.set_source_rgba(1, 1, 1, .7)
            cr.set_line_width(1.5)
            cr.stroke()
        return True


class Barre(Gtk.DrawingArea):
    """La barre de réglage de Pontis (son, lumière…) : piste turquoise, bouton blanc allongé qui s'étire en bougeant.

    Valeur de minimum à 100. couleur : celle de l'icône et de la piste (sinon celle du texte du thème)."""
    __gsignals__ = {"value-changed": (GObject.SignalFlags.RUN_FIRST, None, ())}
    DUREE = .38

    def __init__(self, icone=None, valeur=0, minimum=0, couleur=None, **options):
        super().__init__(height_request=36, can_focus=True, **options)
        self.icone, self.minimum, self.couleur = icone, minimum, couleur
        self.valeur = max(minimum, min(100, valeur))
        self.vu, self.de, self.quand, self.suivi = self.valeur, self.valeur, None, 0
        self.traces = []                                    # (instant, place) : de quoi connaître la vitesse
        self.image, self.tire = None, False
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK
                        | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)

    def get_value(self):
        return self.valeur

    def set_value(self, valeur, glisse=True):
        """glisse : le bouton y va en douceur ; sinon (on le tient à la souris), il suit directement."""
        valeur = max(self.minimum, min(100, round(valeur)))
        if valeur == self.valeur:
            return
        self.valeur = valeur
        if not (animations() and self.get_mapped()):
            self.vu, self.quand = valeur, None
        else:
            if glisse:
                self.de, self.quand = self.vu, time.monotonic()
            elif not self.quand:
                self.vu = valeur
            if not self.suivi:
                self.traces = [(time.monotonic() - .04, self.de if glisse else self.vu)]
                self.suivi = self.add_tick_callback(self.avancer)
        self.queue_draw()
        self.emit("value-changed")

    def partir_de(self, place):
        """Affichée après un changement fait ailleurs (touches du clavier) : le bouton y va depuis son ancienne place."""
        if place is None or place == self.valeur or not (animations() and self.get_mapped()):
            return
        self.vu = self.de = place
        self.quand = time.monotonic()
        self.traces = [(self.quand - .04, place)]
        if not self.suivi:
            self.suivi = self.add_tick_callback(self.avancer)

    def avancer(self, *_):
        maintenant = time.monotonic()
        if self.quand is not None:
            p = min(1.0, (maintenant - self.quand) / (self.DUREE * float(os.environ.get("PONTIS_LENTEUR") or 1)))
            self.vu = self.de + (self.valeur - self.de) * (4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2)
            if p >= 1:
                self.quand = None
        self.traces = [t for t in self.traces if maintenant - t[0] <= .08] + [(maintenant, self.vu)]
        self.queue_draw()
        if self.quand is not None or abs(self.vitesse()) > .01:
            return True
        self.traces, self.suivi = [], 0
        return False

    def vitesse(self):
        """En longueurs de piste par seconde, sur les 40 dernières millisecondes."""
        if len(self.traces) < 2:
            return 0.0
        fin, place = self.traces[-1]
        avant = next((t for t in reversed(self.traces) if fin - t[0] >= .04), self.traces[0])
        return (place - avant[1]) / 100 / max(.04, fin - avant[0])

    def debut(self):
        return 32 if self.icone else 0

    def viser(self, x, glisse):
        x0, largeur = self.debut(), self.get_allocated_width()
        self.set_value((x - x0 - 17) / max(1, largeur - x0 - 34) * 100, glisse)

    def do_button_press_event(self, ev):
        if ev.button == 1:
            self.tire = True
            self.viser(ev.x, True)
        return True

    def do_button_release_event(self, _ev):
        self.tire = False
        return True

    def do_motion_notify_event(self, ev):
        if self.tire:
            self.viser(ev.x, False)
        return True

    def do_scroll_event(self, ev):
        sens = {Gdk.ScrollDirection.UP: 5, Gdk.ScrollDirection.DOWN: -5}.get(ev.direction)
        if ev.direction == Gdk.ScrollDirection.SMOOTH:
            sens = -5 * ev.delta_y
        if sens:
            self.set_value(self.valeur + sens)
        return True

    def do_key_press_event(self, ev):
        sens = {Gdk.KEY_Left: -5, Gdk.KEY_Down: -5, Gdk.KEY_Right: 5, Gdk.KEY_Up: 5}.get(ev.keyval)
        if not sens:
            return False
        self.set_value(self.valeur + sens)
        return True

    def do_draw(self, cr):
        largeur, hauteur = self.get_allocated_width(), self.get_allocated_height()
        y, x0 = hauteur / 2, self.debut()
        if self.couleur:
            encre = self.couleur
        else:
            c = self.get_style_context().get_color(self.get_state_flags())
            encre = (c.red, c.green, c.blue)
        if self.icone:
            echelle = self.get_scale_factor()
            if not self.image or self.image[0] != echelle:
                pix = GdkPixbuf.Pixbuf.new_from_file_at_size(str(DESSINS / f"{self.icone}.svg"), 20 * echelle, 20 * echelle)
                self.image = echelle, Gdk.cairo_surface_create_from_pixbuf(pix, echelle, None)
            cr.set_source_rgb(*encre)
            cr.mask_surface(self.image[1], 0, y - 10)
        centre = x0 + 17 + (largeur - x0 - 34) * self.vu / 100
        rectangle(cr, x0, y - 5, largeur - x0, 10, 5)
        cr.set_source_rgba(*encre, .14)
        cr.fill()
        turquoise = Gdk.RGBA()
        turquoise.parse(accent())
        rectangle(cr, x0, y - 5, max(10, centre - x0), 10, 5)
        Gdk.cairo_set_source_rgba(cr, turquoise)
        cr.fill()
        # le bouton s'étire dans le sens du mouvement et s'affine
        elan = max(-1.0, min(1.0, self.vitesse() / 2.2))
        etire = abs(elan) * 22
        gauche, droite = centre - 17, centre + 17
        if elan > 0:
            gauche, droite = gauche - etire * .7, droite + etire * .3
        else:
            gauche, droite = gauche - etire * .3, droite + etire * .7
        gauche, droite, h = max(x0, gauche), min(largeur, droite), 22 - 6 * abs(elan)
        for marge, ombre in ((3, .05), (2, .08), (1, .12)):
            rectangle(cr, gauche - marge, y - h / 2 - marge + 1.5, droite - gauche + 2 * marge, h + 2 * marge, h / 2 + marge)
            cr.set_source_rgba(0, 0, 0, ombre)
            cr.fill()
        rectangle(cr, gauche, y - h / 2, droite - gauche, h, h / 2)
        cr.set_source_rgb(1, 1, 1)
        cr.fill()
        if self.has_visible_focus():
            rectangle(cr, gauche - 2, y - h / 2 - 2, droite - gauche + 4, h + 4, h / 2 + 2)
            Gdk.cairo_set_source_rgba(cr, turquoise)
            cr.set_line_width(1.5)
            cr.stroke()
        return True


class MiseAuPoint:
    """Anime tout ce qu'une fenêtre (menu, fenêtre de la barre) dessine. centre : le widget autour duquel on zoome."""

    def __init__(self, haut, centre):
        self.haut, self.centre = haut, centre
        self.t = self.battement = None
        self.dedans = False
        self.image = None                # ce que la fenêtre montrait au dernier dessin
        self.garder = False
        haut.connect("draw", self.dessiner)

    def lancer(self, ouvre, fini=None):
        if self.battement:
            self.haut.remove_tick_callback(self.battement)
        lenteur = float(os.environ.get("PONTIS_LENTEUR") or 1)        # pour regarder le mouvement de près
        duree, debut = (OUVERTURE if ouvre else FERMETURE) * lenteur, time.monotonic()
        self.t = 0 if ouvre else 1

        def pas(w, _horloge):
            u = min(1, (time.monotonic() - debut) / duree)
            self.t = u if ouvre else 1 - u
            w.queue_draw()
            if u < 1:
                return True
            self.battement = None
            if ouvre:
                self.t = None            # ouvert : GTK redessine normalement
            if fini:
                fini()
            return False
        self.battement = self.haut.add_tick_callback(pas)
        self.haut.queue_draw()

    def dessiner(self, w, cr):
        if self.dedans or (self.t is None and not self.garder):
            return False
        l, h, echelle = w.get_allocated_width(), w.get_allocated_height(), w.get_scale_factor()
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, l * echelle, h * echelle)
        image.set_device_scale(echelle, echelle)
        self.dedans = True
        w.draw(cairo.Context(image))
        self.dedans = False
        self.image = image
        if self.t is None:
            cr.save()
            cr.set_operator(cairo.OPERATOR_SOURCE)
            cr.set_source_surface(image, 0, 0)
            cr.paint()
            cr.restore()
            return True
        net = 1 - (1 - self.t) ** 3
        reduit = 1 + 14 * (1 - net) / 2.5                      # le flou : l'image réduite puis regrandie
        if reduit > 1.15:
            petit = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, round(l / reduit)), max(1, round(h / reduit)))
            c = cairo.Context(petit)
            c.scale(petit.get_width() / l, petit.get_height() / h)
            c.set_source_surface(image, 0, 0)
            c.get_source().set_filter(cairo.FILTER_GOOD)
            c.paint()
            image, ex, ey = petit, l / petit.get_width(), h / petit.get_height()
        else:
            ex = ey = 1
        milieu = self.centre.translate_coordinates(w, self.centre.get_allocated_width() // 2,
                                                   self.centre.get_allocated_height() // 2) or (l / 2, h / 2)
        cr.save()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        zoom = 1 + .12 * (1 - net)
        cr.translate(*milieu)
        cr.scale(zoom, zoom)
        cr.translate(-milieu[0], -milieu[1])
        cr.scale(ex, ey)
        cr.set_source_surface(image, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_BILINEAR)
        cr.paint_with_alpha(net)
        cr.restore()
        return True


def fantome(image, parent, x, y, l, h):
    """Le système retire un menu d'un coup quand on clique à côté : une copie reste à sa place et s'en va en douceur."""
    import gi
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell as Layer
    if not Layer.is_layer_window(parent):          # dans une application, on ne connaît pas la place à l'écran
        return
    for bord, decale in ((Layer.Edge.LEFT, "x"), (Layer.Edge.TOP, "y")):
        if Layer.get_anchor(parent, bord):
            x, y = (x + Layer.get_margin(parent, bord), y) if decale == "x" else (x, y + Layer.get_margin(parent, bord))
    f = Gtk.Window()
    Layer.init_for_window(f)
    Layer.set_namespace(f, "pontis-menu")
    Layer.set_layer(f, Layer.Layer.OVERLAY)
    Layer.set_exclusive_zone(f, -1)
    for bord, marge in ((Layer.Edge.LEFT, x), (Layer.Edge.TOP, y)):
        Layer.set_anchor(f, bord, True)
        Layer.set_margin(f, bord, marge)
    visuel = f.get_screen().get_rgba_visual()
    if visuel:
        f.set_visual(visuel)
    f.set_app_paintable(True)
    dessin = Gtk.DrawingArea()
    dessin.set_size_request(l, h)

    def peindre(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_surface(image, 0, 0)
        cr.paint()
        return True
    dessin.connect("draw", peindre)
    f.add(dessin)
    effet = MiseAuPoint(f, dessin)
    f.show_all()
    f.input_shape_combine_region(cairo.Region())
    effet.lancer(False, f.destroy)


def animer_menu(menu):
    """Ouverture et fermeture d'un Gtk.Menu. GTK ferme un menu d'un coup : on prend le clic et Échap avant lui."""
    haut = menu.get_toplevel()
    effet = MiseAuPoint(haut, menu)
    effet.garder = True
    etat = dict(ferme=False)

    def fermer(ensuite):
        etat["ferme"] = True

        def fini():
            ensuite()
            menu.popdown()
        effet.lancer(False, fini)

    def dehors(ev):
        fenetre = menu.get_window()
        if not fenetre:
            return True
        _ok, x, y = fenetre.get_origin()
        a = menu.get_allocation()
        return not (x + a.x <= ev.x_root < x + a.x + a.width and y + a.y <= ev.y_root < y + a.y + a.height)

    def relache(_m, _ev):
        if etat["ferme"]:
            return True
        ligne = menu.get_selected_item()
        if not ligne or dehors(_ev) or ligne.get_submenu() or not ligne.get_sensitive():
            return False
        fermer(ligne.activate)
        return True

    def presse(_m, ev):
        if etat["ferme"]:
            return True
        if not dehors(ev):
            return False
        sous = [i.get_submenu() for i in menu.get_children() if i.get_submenu()]
        if any(s.get_mapped() for s in sous):
            return False
        fermer(lambda: None)
        return True

    def touche(_m, ev):
        if ev.keyval != Gdk.KEY_Escape or etat["ferme"]:
            return etat["ferme"]
        fermer(lambda: None)
        return True

    def apparait(_m):
        etat["ferme"] = False
        effet.lancer(True)
    def disparait(_m):
        attache = menu.get_attach_widget()
        fenetre = haut.get_window()
        if etat["ferme"] or effet.image is None or attache is None or fenetre is None:
            return
        _ok, x, y = fenetre.get_origin()
        e = effet.image.get_device_scale()[0]                  # à cet instant, le menu lui-même n'a plus de taille
        fantome(effet.image, attache.get_toplevel(), x, y,
                int(effet.image.get_width() / e), int(effet.image.get_height() / e))

    menu.connect("map", apparait)
    menu.connect("hide", disparait)
    menu.connect("button-release-event", relache)
    menu.connect("button-press-event", presse)
    menu.connect("key-press-event", touche)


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
    if animations():
        animer_menu(menu)
