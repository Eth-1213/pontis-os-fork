"""Les fenêtres en verre de la barre du haut : une par icône (Wi-Fi, son, écran, batterie, horloge, extinction).

Une seule est ouverte à la fois. Elle se ferme avec Échap, un clic à côté ou un second clic sur son icône. GPL-3.0."""
import os
import re
import subprocess
import threading
import time

import cairo
import gi
for _nom, _version in (("Gtk", "3.0"), ("Gdk", "3.0"), ("GtkLayerShell", "0.1")):
    gi.require_version(_nom, _version)
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, GtkLayerShell as Layer, Pango  # noqa: E402

import historique  # noqa: E402
import systeme  # noqa: E402
import verre  # noqa: E402

DESSINS = verre.DESSINS
HAUT = 62                                                   # sous la barre
GLISSE = .45                                                # le temps que met une fenêtre à changer de taille
LARGEURS = {"bluetooth": 300, "wifi": 300, "son": 300, "lum": 300, "pile": 300, "heure": 320, "marche": 240}
NOIR, BLANC = "#000000", "#ffffff"

CSS = """
#panneau { background: transparent; }
#panneau * { font-family: Inter, sans-serif; text-shadow: none; -gtk-icon-shadow: none; }
#panneau label { color: #ffffff; font-size: 13.5px; }
#panneau button { background: none; border: none; box-shadow: none; outline: none; min-width: 0; min-height: 0; padding: 0; }
#panneau #feuille { padding: 14px; }
#panneau #titre-feuille { font-size: 16px; font-weight: bold; }
#panneau #section { font-size: 12px; font-weight: 600; color: rgba(255,255,255,.66); }
#panneau #petit { font-size: 11.5px; color: rgba(255,255,255,.66); }
#panneau #fort { font-weight: bold; }
#panneau #ligne { min-height: 1px; background: rgba(255,255,255,.14); margin: 8px 4px; }
#panneau button#rang, #panneau button#lien { border-radius: 12px; padding: 0 4px; }
#panneau button#rang:hover, #panneau button#lien:hover, #panneau button#efface:hover, #panneau button#fleche:hover { background: rgba(255,255,255,.10); }
#panneau button#efface, #panneau button#fleche { border-radius: 8px; padding: 2px 6px; }
#panneau button#efface label { font-size: 12px; color: rgba(255,255,255,.66); }
#panneau #notif { background: rgba(255,255,255,.10); border-radius: 16px; padding: 10px; }
#panneau #jour-semaine { font-size: 11.5px; color: rgba(255,255,255,.66); }
#panneau #jour, #panneau #aujourdhui { min-width: 26px; min-height: 26px; }
#panneau #aujourdhui { background: @accent; color: #000000; font-weight: bold; border-radius: 13px; }
"""


def dessin(nom, taille, couleur=BLANC, echelle=1):
    """Une icône de la barre (Phosphor), dans la couleur voulue : surface cairo à l'échelle de l'écran."""
    svg = (DESSINS / f"{nom}.svg").read_text().replace("currentColor", couleur)
    t = taille * echelle
    svg = svg.replace("<svg ", f'<svg width="{t}" height="{t}" ', 1)
    flux = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
    return Gdk.cairo_surface_create_from_pixbuf(GdkPixbuf.Pixbuf.new_from_stream(flux, None), echelle, None)


def image(nom, taille, couleur=BLANC, echelle=1):
    return Gtk.Image.new_from_surface(dessin(nom, taille, couleur, echelle))


def icone_batterie(batterie):
    if batterie["etat"] == "charge":
        return "battery-charging-fill"
    p = batterie["pourcent"]
    return "battery-high-fill" if p > 66 else "battery-medium-fill" if p > 25 else "battery-low-fill"


def icone_reseau(signal):
    return "wifi-high-fill" if signal > 66 else "wifi-medium-fill" if signal > 33 else "wifi-low-fill"


# ---------- ce que chaque fenêtre affiche (lu hors de l'interface : ces outils peuvent être lents) ----------
def lire_wifi(rescanner=False):
    appareils = systeme.lancer(["nmcli", "-t", "-f", "TYPE", "device"])
    if appareils[0] != 0 or "wifi" not in appareils[1].split():
        return dict(present=False, actif=False, reseaux=[], connus=set())
    actif = systeme.wifi_actif()
    reseaux = systeme.wifi_liste(rescanner) if actif else []
    return dict(present=True, actif=actif, reseaux=reseaux[:5], connus=systeme.wifi_connus() if actif else set())


def lire_bluetooth():
    present = systeme.lancer(["bluetoothctl", "list"], delai=5)
    if present[0] != 0 or "Controller" not in present[1]:
        return dict(present=False, actif=False, appareils=[])
    actif = systeme.bluetooth_actif()
    appareils = systeme.bluetooth_liste() if actif else []
    return dict(present=True, actif=actif, appareils=[a for a in appareils if a["paired"]][:5])


def icone_appareil(nom):
    for motif, icone in ((r"head|casque|airpod|bud|écouteur", "headphones-fill"), (r"mouse|souris", "mouse-fill"),
                         (r"keyboard|clavier|keys", "keyboard-fill"), (r"phone|téléphone|pixel|galaxy", "device-mobile-fill"),
                         (r"speaker|enceinte|sound", "speaker-hifi-fill")):
        if re.search(motif, nom, re.I):
            return icone
    return "bluetooth-bold"


def lire_son():
    sorties = systeme.audio_liste()["sorties"]
    return dict(sorties=sorties, courant=next((s for s in sorties if s["defaut"]), sorties[0] if sorties else None))


def lire_pile():
    profil = systeme.lancer(["powerprofilesctl", "get"])
    return dict(batterie=systeme.batterie_lire(), profil=profil[1].strip() if profil[0] == 0 else None)


LECTURES = {"bluetooth": lire_bluetooth, "wifi": lire_wifi, "son": lire_son, "pile": lire_pile, "lum": lambda: dict(ecran=systeme.luminosite_lire())}


class Panneaux:
    """bureau : la barre (son verre, ses textes, son écran) ; boutons : nom → bouton de la barre."""

    def __init__(self, bureau, txt):
        self.bureau, self.txt = bureau, txt
        self.fenetre = self.ouvert = self.carte = self.feuille = self.effet = None
        self.mois, self.tour = None, 0
        self.inter = self.entete = self.pied = self.barre = None
        self.reglage, self.places = None, {}             # la barre des touches du clavier ; dernières valeurs vues
        self.css = Gtk.CssProvider()

    # -- ouvrir, fermer
    def basculer(self, nom):
        if self.ouvert == nom:
            return self.fermer(doucement=True)
        self.fermer()
        self.fermer_reglage()
        self.ouvert, self.mois = nom, None
        self.marquer(True)
        self.lire(montrer=True)

    def lire(self, montrer=False, rescanner=False):
        """Les réglages sont lus à côté, puis la fenêtre est (re)dessinée."""
        nom, self.tour = self.ouvert, self.tour + 1
        tour = self.tour

        def travail():
            try:
                lecture = LECTURES.get(nom, dict)
                donnees = lecture(True) if rescanner else lecture()
            except systeme.ErreurSysteme as erreur:
                donnees = dict(erreur=str(erreur))
            GLib.idle_add(arrive, donnees)

        def arrive(donnees):
            if tour != self.tour or nom != self.ouvert:      # fermée ou changée entre-temps
                return False
            premier = self.fenetre is None
            if premier:
                self.creer()
            self.remplir(donnees)
            if premier:
                self.fenetre.show_all()
                if verre.animations():
                    self.effet.lancer(True)
                if nom == "wifi" and donnees.get("actif"):   # puis on cherche les réseaux, sans faire attendre
                    self.lire(rescanner=True)
            return False
        threading.Thread(target=travail, daemon=True).start()

    def fermer(self, doucement=False):
        """doucement : la personne ferme la fenêtre, on l'anime. Sinon (autre fenêtre, commande), tout de suite."""
        self.tour += 1
        if self.ouvert:
            self.marquer(False)
        self.ouvert = None
        fenetre, effet = self.fenetre, self.effet
        self.fenetre = self.carte = self.feuille = self.effet = None
        if fenetre and doucement and verre.animations():
            fenetre.input_shape_combine_region(cairo.Region())        # les clics passent déjà à travers
            Layer.set_keyboard_mode(fenetre, Layer.KeyboardMode.NONE)
            effet.lancer(False, fenetre.destroy)
        elif fenetre:
            fenetre.destroy()
        return False

    def marquer(self, oui):
        bouton = self.bureau.icones_barre.get(self.ouvert)
        if bouton:
            bouton.set_name("ouvert" if oui else "")

    def creer(self):
        b = self.bureau
        f = self.fenetre = b.fenetre("panneau", (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT))
        f.set_visual(f.get_screen().get_rgba_visual())
        Layer.set_layer(f, Layer.Layer.OVERLAY)
        Layer.set_exclusive_zone(f, -1)
        Layer.set_keyboard_mode(f, Layer.KeyboardMode.EXCLUSIVE)
        f.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.css.load_from_data(("@define-color accent %s;\n" % verre.accent() + CSS).encode())
        Gtk.StyleContext.add_provider_for_screen(f.get_screen(), self.css, 801)
        largeur = LARGEURS[self.ouvert]
        bouton = b.icones_barre[self.ouvert]
        centre = bouton.translate_coordinates(b.haut, bouton.get_allocated_width() // 2, 0)
        x = min(b.largeur - 20 - largeur, max(20, (centre[0] if centre else b.largeur) - largeur // 2))
        carte = self.carte = Gtk.Box(name="carte-panneau", halign=Gtk.Align.START, valign=Gtk.Align.START,
                                     margin_start=x, margin_top=HAUT)
        carte.set_size_request(largeur, -1)

        carte.glisse = None
        carte.connect("draw", self.peindre_carte)
        f.add(carte)
        self.effet = verre.MiseAuPoint(f, carte)
        f.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and (self.fermer(doucement=True) or True))
        f.connect("button-press-event", self.clic_dehors)
        # la barre reste cliquable : la fenêtre ne prend les clics que sous elle
        f.connect("realize", lambda w: w.get_window().input_shape_combine_region(
            cairo.Region(cairo.RectangleInt(0, HAUT - 6, b.largeur, b.hauteur - HAUT + 6)), 0, 0))

    # -- la fenêtre change de taille : elle glisse, l'ancien contenu s'efface et le nouveau apparaît
    def peindre_carte(self, carte, cr):
        a, b, g = carte.get_allocation(), self.bureau, carte.glisse
        if not g:
            b.verre.dessiner(cr, a.width, a.height, 22, a.x, a.y, b.clair)
            return False
        p = g["p"]
        e = 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
        h = g["h0"] + (g["h1"] - g["h0"]) * e
        cr.save()
        b.verre.dessiner(cr, a.width, h, 22, a.x, a.y, b.clair)
        cr.restore()

        def haut_de(w):
            place = w.translate_coordinates(carte, 0, 0) if w else None
            return place[1] if place else None
        feuille, entete, pied = g["feuille"], g["entete"], haut_de(g["pied"])
        tete = haut_de(entete)
        tete = tete + entete.get_allocated_height() if tete is not None else 0
        bas = g["h1"] - pied if pied is not None else 14        # le lien vers les réglages suit le bord

        def morceau(y, hauteur, dessiner, opacite=1.0, decale=0.0):
            if hauteur <= 0 or opacite <= 0:
                return
            cr.save()
            cr.rectangle(0, y, a.width, hauteur)
            cr.clip()
            cr.push_group()
            cr.translate(0, decale)
            dessiner()
            cr.pop_group_to_source()
            cr.paint_with_alpha(opacite)
            cr.restore()

        def nouveau():
            carte.propagate_draw(feuille, cr)

        def ancien():
            cr.set_source_surface(g["photo"], 0, 0)
            cr.paint()
        if g["h1"] < g["h0"]:
            reste, arrive = (.65 - e) / .65, (e - .55) / .45
        else:
            reste, arrive = (.45 - e) / .45, (e - .35) / .65
        morceau(tete, min(h, g["h0"]) - g["bas"] - tete, ancien, max(0, min(1, reste)))
        morceau(tete, min(h, g["h1"]) - bas - tete, nouveau, max(0, min(1, arrive)))
        morceau(0, tete, nouveau)
        morceau(h - bas, bas, nouveau, decale=h - g["h1"])
        return True

    def photo(self):
        """Ce que la fenêtre montre, avant d'être redessinée."""
        carte = self.carte
        if not (self.feuille and carte.get_mapped() and verre.animations()):
            return None
        a, echelle, g = carte.get_allocation(), self.bureau.echelle, carte.glisse
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, a.width * echelle, a.height * echelle)
        image.set_device_scale(echelle, echelle)
        carte.propagate_draw(self.feuille, cairo.Context(image))
        hauteur = a.height
        if g:                                               # déjà en train de glisser : on repart d'où elle est
            p = g["p"]
            e = 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
            hauteur = round(g["h0"] + (g["h1"] - g["h0"]) * e)
        pied = self.pied.translate_coordinates(carte, 0, 0) if self.pied else None
        return dict(photo=image, h0=hauteur, bas=a.height - pied[1] if pied and not g else 50 if pied else 14)

    def glisser(self, avant):
        carte, largeur = self.carte, LARGEURS[self.ouvert]
        carte.glisse = None
        carte.set_size_request(largeur, -1)
        h1 = self.feuille.get_preferred_height_for_width(largeur)[1]
        if abs(h1 - avant["h0"]) < 2:
            return
        g = carte.glisse = dict(avant, h1=h1, p=0.0, feuille=self.feuille, entete=self.entete, pied=self.pied)
        carte.set_size_request(largeur, max(h1, avant["h0"]))
        duree = GLISSE * float(os.environ.get("PONTIS_LENTEUR") or 1)
        debut = time.monotonic()

        def pas(w, _horloge):
            if w.glisse is not g:                           # un nouveau contenu a pris la suite
                return False
            g["p"] = min(1.0, (time.monotonic() - debut) / duree)
            if g["p"] >= 1:
                w.glisse = None
                w.set_size_request(largeur, -1)
            w.queue_draw()
            return w.glisse is g
        carte.add_tick_callback(pas)

    def clic_dehors(self, _f, ev):
        a = self.carte.get_allocation()
        if ev.window == self.fenetre.get_window() and not (a.x <= ev.x < a.x + a.width and a.y <= ev.y < a.y + a.height):
            self.fermer(doucement=True)
            return True
        return False

    def remplir(self, donnees):
        avant, mouvement = None, None
        if self.feuille:
            avant = self.photo()
            mouvement = self.inter.mouvement() if self.inter else None
            self.feuille.destroy()
        self.donnees, self.inter, self.entete, self.pied, self.barre = donnees, None, None, None, None
        self.feuille = Gtk.Box(name="feuille", orientation=Gtk.Orientation.VERTICAL, hexpand=True, valign=Gtk.Align.START)
        getattr(self, "f_" + self.ouvert)(donnees)
        self.carte.add(self.feuille)
        self.carte.show_all()
        if self.barre:
            self.barre.partir_de(self.places.get(self.ouvert))
            self.places[self.ouvert] = self.barre.get_value()
        if self.inter:
            self.inter.reprendre(mouvement)
        if avant:
            self.glisser(avant)

    # -- la barre qui apparaît quand on appuie sur les touches de volume ou de luminosité
    def montrer_reglage(self, nom):
        if self.ouvert == nom:                              # sa fenêtre est déjà là : elle suit
            return self.lire()

        def travail():
            try:
                donnees = LECTURES[nom]()
            except systeme.ErreurSysteme:
                return
            if nom == "son":
                s = donnees.get("courant")
                if s:
                    muet = s["muet"]
                    GLib.idle_add(self.afficher_reglage, nom, "speaker-slash-fill" if muet else "speaker-high-fill",
                                  0 if muet else s["volume"] or 0)
            elif donnees.get("ecran"):
                GLib.idle_add(self.afficher_reglage, nom, "sun-fill", donnees["ecran"]["pourcent"])
        threading.Thread(target=travail, daemon=True).start()

    def afficher_reglage(self, nom, icone, valeur):
        self.fermer()
        avant = self.places.get(nom)
        r = self.reglage
        if r:
            GLib.source_remove(r["minuterie"])
            barre = r["barre"]
            if r["nom"] != nom or barre.icone != icone:
                barre.icone, barre.image = icone, None
                if r["nom"] != nom:
                    barre.vu = barre.valeur = valeur
                r["nom"] = nom
            barre.set_value(valeur)
            barre.queue_draw()
        else:
            b, largeur = self.bureau, 300
            f = b.fenetre("osd", (Layer.Edge.TOP, Layer.Edge.RIGHT))
            f.set_visual(f.get_screen().get_rgba_visual())
            Layer.set_layer(f, Layer.Layer.OVERLAY)
            Layer.set_exclusive_zone(f, -1)
            Layer.set_margin(f, Layer.Edge.TOP, HAUT)
            Layer.set_margin(f, Layer.Edge.RIGHT, 20)
            carte = Gtk.Box()
            carte.set_size_request(largeur, -1)

            def peindre(w, cr):
                a = w.get_allocation()
                b.verre.dessiner(cr, a.width, a.height, 22, b.largeur - 20 - largeur, HAUT, b.clair)
                return False
            carte.connect("draw", peindre)
            barre = verre.Barre(icone, valeur, couleur=(1, 1, 1), margin=14, hexpand=True)
            barre.set_can_focus(False)
            carte.add(barre)
            f.add(carte)
            effet = verre.MiseAuPoint(f, carte)
            f.connect("realize", lambda w: w.get_window().input_shape_combine_region(cairo.Region(), 0, 0))
            r = self.reglage = dict(nom=nom, fenetre=f, barre=barre, effet=effet)
            f.show_all()
            if verre.animations():
                effet.lancer(True)
            barre.partir_de(avant)
        self.places[nom] = r["barre"].get_value()
        r["minuterie"] = GLib.timeout_add(1500, self.fermer_reglage, True)
        return False

    def fermer_reglage(self, doucement=False):
        r, self.reglage = self.reglage, None
        if not r:
            return False
        if not doucement:
            GLib.source_remove(r["minuterie"])
        if doucement and verre.animations():
            r["effet"].lancer(False, r["fenetre"].destroy)
        else:
            r["fenetre"].destroy()
        return False

    # -- les pièces
    def ajouter(self, widget):
        self.feuille.pack_start(widget, False, False, 0)
        return widget

    def texte(self, valeur, nom=None, **options):
        t = Gtk.Label(label=valeur, xalign=0, **options)
        if nom:
            t.set_name(nom)
        return t

    def bouton(self, contenu, action, nom):
        b = Gtk.Button(name=nom, relief=Gtk.ReliefStyle.NONE, can_focus=False)
        b.add(contenu)
        b.connect("clicked", lambda _b: action())
        return b

    def tete(self, titre, fin=None):
        ligne = Gtk.Box(margin_start=4, margin_end=4, margin_bottom=10, height_request=26)
        ligne.pack_start(self.texte(titre, "titre-feuille"), True, True, 0)
        if fin:
            ligne.pack_end(fin, False, False, 0)
        self.entete = self.ajouter(ligne)

    def trait(self):
        self.ajouter(Gtk.Box(name="ligne"))

    def vide(self, message):
        self.ajouter(self.texte(message, "petit", margin=8, wrap=True, max_width_chars=30))

    def rond(self, nom, allume):
        """La pastille ronde d'une rangée : turquoise quand c'est le choix actif."""
        zone = Gtk.DrawingArea(valign=Gtk.Align.CENTER)
        zone.set_size_request(34, 34)
        surface = dessin(nom, 17, NOIR if allume else BLANC, self.bureau.echelle)

        def peindre(_w, cr):
            cr.arc(17, 17, 17, 0, 6.2832)
            if allume:
                Gdk.cairo_set_source_rgba(cr, self.accent())
            else:
                cr.set_source_rgba(1, 1, 1, .11)
            cr.fill()
            cr.set_source_surface(surface, 8.5, 8.5)
            cr.paint()
        zone.connect("draw", peindre)
        return zone

    def accent(self):
        c = Gdk.RGBA()
        c.parse(verre.accent())
        return c

    def rang(self, nom_icone, titre, action, sous=None, allume=False, fin=None):
        ligne = Gtk.Box(spacing=11, height_request=46)
        ligne.pack_start(self.rond(nom_icone, allume), False, False, 0)
        noms = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, valign=Gtk.Align.CENTER)
        noms.add(self.texte(titre, "fort" if allume else None, ellipsize=Pango.EllipsizeMode.END, max_width_chars=24))
        if sous:
            noms.add(self.texte(sous, "petit"))
        ligne.pack_start(noms, True, True, 0)
        if fin:
            fin.set_valign(Gtk.Align.CENTER)
            ligne.pack_end(fin, False, False, 0)
        return self.ajouter(self.bouton(ligne, action, "rang"))

    def bascule(self, allumee, action):
        """action(voulu) : lancée quand on actionne l'interrupteur ; le temps de le voir glisser, puis la suite."""
        inter = verre.Interrupteur(active=allumee, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, can_focus=False)
        inter.connect("notify::active", lambda w, _p: action(w.get_active()))
        self.inter = inter
        return inter

    def curseur(self, nom_icone, valeur, changer):
        """La barre de réglage avec son icône. changer(valeur de 0 à 100) au fil du glissement."""
        barre = verre.Barre(nom_icone, valeur, couleur=(1, 1, 1), margin_start=4, margin_end=4)
        barre.set_can_focus(False)
        self.barre = barre
        etat = dict(envoye=None, minuterie=None)

        def envoyer():
            etat["minuterie"] = None
            if etat["envoye"] != barre.get_value():
                etat["envoye"] = barre.get_value()
                changer(barre.get_value())
            return False

        def bouge(_b):
            if not etat["minuterie"]:                        # au plus une commande tous les 60 ms
                etat["minuterie"] = GLib.timeout_add(60, envoyer)
        barre.connect("value-changed", bouge)
        return self.ajouter(barre)

    def lien(self, titre, page):
        self.pied = self.ajouter(Gtk.Box(orientation=Gtk.Orientation.VERTICAL))
        self.pied.add(Gtk.Box(name="ligne"))
        ligne = Gtk.Box(height_request=28)
        ligne.pack_start(self.texte(titre, "fort"), True, True, 0)
        ligne.pack_end(image("caret-right-bold", 13, BLANC, self.bureau.echelle), False, False, 0)
        self.pied.add(self.bouton(ligne, lambda: self.partir("pontis-parametres", page), "lien"))

    def partir(self, *commande):
        self.fermer()
        self.bureau.commande(*commande)

    def agir(self, action, relire=True):
        """Une commande qui peut durer (se connecter…) : à côté, puis la fenêtre est relue."""
        def travail():
            try:
                action()
            except (systeme.ErreurSysteme, OSError, subprocess.SubprocessError) as erreur:
                GLib.idle_add(self.bureau.commande, "notify-send", "-a", "Pontis", str(erreur))
            if relire:
                GLib.idle_add(lambda: self.ouvert and self.lire() and False)
        threading.Thread(target=travail, daemon=True).start()

    # -- les six fenêtres
    def f_wifi(self, d):
        t = self.txt
        if not d.get("present"):
            self.tete("Wi-Fi")
            self.vide(t["pas_de_wifi"])
            return self.lien(t["reglages_reseau"], "reseau")
        actif = d["actif"]
        self.tete("Wi-Fi", self.bascule(actif, lambda oui: self.agir(lambda: systeme.wifi_activer(oui))))
        if not actif:
            self.vide(t["wifi_coupe"])
        elif not d["reseaux"]:
            self.vide(t["aucun_reseau"])
        for r in d["reseaux"]:
            def choisir(r=r):
                if r["actif"]:
                    return
                if r["securise"] and r["ssid"] not in d["connus"]:     # le mot de passe se tape dans les Paramètres
                    return self.partir("pontis-parametres", "reseau")
                self.agir(lambda: systeme.wifi_connecter(r["ssid"]))
            fin = None
            if r["actif"]:
                fin = image("check-bold", 17, verre.accent(), self.bureau.echelle)
            elif r["securise"]:
                fin = image("lock-simple-fill", 14, "#b4b4b6", self.bureau.echelle)
            self.rang(icone_reseau(r["signal"]), r["ssid"], choisir, sous=t["connecte"] if r["actif"] else None,
                      allume=r["actif"], fin=fin)
        self.lien(t["reglages_reseau"], "reseau")

    def f_bluetooth(self, d):
        t = self.txt
        if not d.get("present"):
            self.tete("Bluetooth")
            self.vide(t["pas_de_bluetooth"])
            return self.lien(t["reglages_bluetooth"], "bluetooth")
        actif = d["actif"]
        self.tete("Bluetooth", self.bascule(actif, lambda oui: self.agir(lambda: systeme.bluetooth_activer(oui))))
        if not actif:
            self.vide(t["bluetooth_coupe"])
        elif not d["appareils"]:
            self.vide(t["aucun_appareil"])
        for a in d["appareils"]:
            relie = a["connected"]
            self.rang(icone_appareil(a["nom"]), a["nom"],
                      lambda a=a: self.agir(lambda: systeme.bluetooth_agir("deconnecter" if a["connected"] else "connecter", a["mac"])),
                      sous=t["connecte"] if relie else None, allume=relie,
                      fin=image("check-bold", 17, verre.accent(), self.bureau.echelle) if relie else None)
        self.lien(t["reglages_bluetooth"], "bluetooth")

    def f_son(self, d):
        t = self.txt
        self.tete(t["son"])
        courant = d.get("courant")
        if not courant:
            self.vide(t["pas_de_son"])
        else:
            def regler(v):
                self.bureau.commande("wpctl", "set-mute", str(courant["id"]), "0")
                self.bureau.commande("wpctl", "set-volume", str(courant["id"]), f"{v}%")
            self.curseur("speaker-slash-fill" if courant["muet"] else "speaker-high-fill",
                         0 if courant["muet"] else courant["volume"] or 0, regler)
            self.ajouter(self.texte(t["sortie"], "section", margin_start=4, margin_top=14, margin_bottom=4))
            for s in d["sorties"][:4]:
                casque = re.search(r"head|casque|écouteur|airpod", s["nom"], re.I)
                self.rang("headphones-fill" if casque else "speaker-hifi-fill", s["nom"],
                          lambda s=s: self.agir(lambda: systeme.audio_defaut(s["id"])), allume=s["defaut"],
                          fin=image("check-bold", 17, verre.accent(), self.bureau.echelle) if s["defaut"] else None)
        self.lien(t["reglages_son"], "son")

    def f_lum(self, d):
        t = self.txt
        self.tete(t["affichage"])
        ecran = d.get("ecran")
        if ecran:                                            # un écran externe ou virtuel n'a pas ce réglage
            self.curseur("sun-fill", ecran["pourcent"],
                         lambda v: self.agir(lambda: systeme.luminosite_definir(v), relire=False))
            self.trait()
        sombre = not self.bureau.clair

        def changer(_oui):
            GLib.timeout_add(int(verre.Interrupteur.DUREE * 1000),
                             lambda: self.partir("pontis-style", "PontisClair" if sombre else "Pontis"))
        inter = self.bascule(sombre, changer)
        self.rang("moon-fill", t["mode_sombre"], lambda: inter.set_active(not inter.get_active()), fin=inter)
        self.lien(t["reglages_affichage"], "ecran")

    def f_pile(self, d):
        t = self.txt
        b = d.get("batterie")
        if not b:
            self.tete(t["batterie"])
        else:
            self.tete(t["batterie"], self.texte(f"{b['pourcent']} %", "titre-feuille"))
            jauge = Gtk.DrawingArea(height_request=12, margin_start=4, margin_end=4)

            def peindre(w, cr):
                l = w.get_allocated_width()
                verre.rectangle(cr, 0, 0, l, 12, 6)
                cr.set_source_rgba(1, 1, 1, .14)
                cr.fill()
                verre.rectangle(cr, 0, 0, max(12, l * b["pourcent"] / 100), 12, 6)
                Gdk.cairo_set_source_rgba(cr, self.accent())
                cr.fill()
            jauge.connect("draw", peindre)
            self.ajouter(jauge)
            etat = {"charge": t["en_charge"], "decharge": t["sur_batterie"], "pleine": t["chargee"]}.get(b["etat"])
            if etat:
                self.ajouter(self.texte(etat, "petit", margin_start=4, margin_top=8))
        if d.get("profil"):
            if b:
                self.trait()
            econome = d["profil"] == "power-saver"
            inter = self.bascule(econome, lambda oui: self.agir(lambda: systeme.lancer(
                ["powerprofilesctl", "set", "power-saver" if oui else "balanced"])))
            self.rang("leaf-fill", t["economie"], lambda: inter.set_active(not inter.get_active()), fin=inter)
        self.lien(t["reglages_energie"], "energie")

    def f_heure(self, _d):
        t = self.txt
        liste = historique.lire()

        def effacer():
            historique.effacer()
            self.remplir({})
        self.tete(t["notifications"], self.bouton(self.texte(t["effacer"]), effacer, "efface") if liste else None)
        if not liste:
            self.vide(t["aucune_notification"])
        for n in liste:
            appli = n["appli"].lower()
            icone = "bag-fill" if "store" in appli or "boutique" in appli else "camera-fill" if "captur" in appli or "screen" in appli else "bell-fill"
            ligne = Gtk.Box(name="notif", spacing=11, margin_bottom=8)
            ligne.pack_start(self.rond(icone, True), False, False, 0)
            noms = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
            noms.add(self.texte(n["appli"] or "Pontis", "petit"))
            noms.add(self.texte(n["resume"], "fort", ellipsize=Pango.EllipsizeMode.END, max_width_chars=22))
            ligne.pack_start(noms, True, True, 0)
            minutes = max(0, int((time.time() - n["quand"]) // 60))
            quand = t["maintenant"] if not minutes else f"{minutes} min" if minutes < 60 else f"{minutes // 60} h"
            ligne.pack_end(self.texte(quand, "petit", valign=Gtk.Align.START), False, False, 0)
            self.ajouter(ligne)
        self.trait()
        self.calendrier()

    def calendrier(self):
        ici = GLib.DateTime.new_now_local()
        annee, mois = self.mois or (ici.get_year(), ici.get_month())
        premier = GLib.DateTime.new_local(annee, mois, 1, 12, 0, 0)

        def tourner(pas):
            n = annee * 12 + mois - 1 + pas
            self.mois = (n // 12, n % 12 + 1)
            self.remplir({})
        ligne = Gtk.Box(margin_start=4, margin_bottom=4, spacing=4)
        ligne.pack_start(self.texte(premier.format("%OB %Y").capitalize(), "fort"), True, True, 0)
        for icone, pas in (("caret-right-bold", 1), ("caret-left-bold", -1)):
            ligne.pack_end(self.bouton(image(icone, 14, "#c8c8ca", self.bureau.echelle), lambda p=pas: tourner(p), "fleche"),
                           False, False, 0)
        self.ajouter(ligne)
        grille = Gtk.Grid(column_homogeneous=True, row_spacing=2)
        lundi = GLib.DateTime.new_local(2024, 1, 1, 12, 0, 0)
        for i in range(7):
            jour = lundi.add_days(i).format("%a")
            jour = jour[2:] if jour.startswith("ال") else jour
            grille.attach(Gtk.Label(label=jour[:1].upper(), name="jour-semaine"), i, 0, 1, 1)
        decalage = premier.get_day_of_week() - 1
        nombre = premier.add_months(1).add_days(-1).get_day_of_month()
        for n in range(1, nombre + 1):
            place = decalage + n - 1
            aujourdhui = (annee, mois, n) == (ici.get_year(), ici.get_month(), ici.get_day_of_month())
            grille.attach(Gtk.Label(label=str(n), name="aujourdhui" if aujourdhui else "jour", halign=Gtk.Align.CENTER),
                          place % 7, 1 + place // 7, 1, 1)
        self.ajouter(grille)

    def f_marche(self, _d):
        t = self.txt
        self.rang("lock-simple-fill", t["verrouiller"], lambda: self.partir("pontis-verrouiller"))
        self.rang("moon-fill", t["veille"], lambda: self.partir("systemctl", "suspend"))
        self.rang("sign-out", t["deconnexion"], lambda: self.partir("pontis-fermer-session"))
        self.trait()
        self.rang("arrow-clockwise", t["redemarrer"], lambda: self.partir("systemctl", "reboot"))
        self.rang("power-menu", t["eteindre"], lambda: self.partir("systemctl", "poweroff"))
