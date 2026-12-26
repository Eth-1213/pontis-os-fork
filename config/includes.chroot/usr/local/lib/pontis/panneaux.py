"""Les fenêtres en verre de la barre du haut : une par icône (Wi-Fi, son, écran, batterie, horloge, extinction).

Une seule est ouverte à la fois. Elle se ferme avec Échap, un clic à côté ou un second clic sur son icône. GPL-3.0."""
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
        self.css = Gtk.CssProvider()

    # -- ouvrir, fermer
    def basculer(self, nom):
        if self.ouvert == nom:
            return self.fermer(doucement=True)
        self.fermer()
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

        def peindre(w, cr):
            a = w.get_allocation()
            b.verre.dessiner(cr, a.width, a.height, 22, a.x, a.y, b.clair)
            return False
        carte.connect("draw", peindre)
        f.add(carte)
        self.effet = verre.MiseAuPoint(f, carte)
        f.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and (self.fermer(doucement=True) or True))
        f.connect("button-press-event", self.clic_dehors)
        # la barre reste cliquable : la fenêtre ne prend les clics que sous elle
        f.connect("realize", lambda w: w.get_window().input_shape_combine_region(
            cairo.Region(cairo.RectangleInt(0, HAUT - 6, b.largeur, b.hauteur - HAUT + 6)), 0, 0))

    def clic_dehors(self, _f, ev):
        a = self.carte.get_allocation()
        if ev.window == self.fenetre.get_window() and not (a.x <= ev.x < a.x + a.width and a.y <= ev.y < a.y + a.height):
            self.fermer(doucement=True)
            return True
        return False

    def remplir(self, donnees):
        if self.feuille:
            self.feuille.destroy()
        self.donnees = donnees
        self.feuille = Gtk.Box(name="feuille", orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        getattr(self, "f_" + self.ouvert)(donnees)
        self.carte.add(self.feuille)
        self.carte.show_all()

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
        self.ajouter(ligne)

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
        return inter

    def glisser_puis(self, action):
        """Une commande d'interrupteur : la fenêtre n'est relue qu'une fois le bouton arrivé."""
        def faire():
            debut = time.monotonic()
            action()
            time.sleep(max(0, verre.Interrupteur.DUREE - (time.monotonic() - debut)))
        self.agir(faire)

    def curseur(self, nom_icone, valeur, changer):
        """La grande réglette blanche avec son icône. changer(valeur de 0 à 100) au fil du glissement."""
        zone = Gtk.DrawingArea(height_request=36)
        zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.BUTTON1_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        etat = dict(v=max(0, min(100, valeur)), envoye=None, minuterie=None)
        surface = dessin(nom_icone, 17, NOIR, self.bureau.echelle)

        def peindre(w, cr):
            l = w.get_allocated_width()
            verre.rectangle(cr, 0, 0, l, 36, 18)
            cr.set_source_rgba(1, 1, 1, .14)
            cr.fill()
            verre.rectangle(cr, 0, 0, 36 + (l - 36) * etat["v"] / 100, 36, 18)
            cr.set_source_rgb(1, 1, 1)
            cr.fill()
            cr.set_source_surface(surface, 9.5, 9.5)
            cr.paint()

        def envoyer():
            etat["minuterie"] = None
            if etat["envoye"] != etat["v"]:
                etat["envoye"] = etat["v"]
                changer(etat["v"])
            return False

        def mettre(v):
            etat["v"] = max(0, min(100, round(v)))
            zone.queue_draw()
            if not etat["minuterie"]:                        # au plus une commande tous les 60 ms
                etat["minuterie"] = GLib.timeout_add(60, envoyer)

        def pointer(w, ev):
            mettre((ev.x - 18) / max(1, w.get_allocated_width() - 36) * 100)
            return True

        def molette(_w, ev):
            sens = {Gdk.ScrollDirection.UP: 5, Gdk.ScrollDirection.DOWN: -5}.get(ev.direction)
            if ev.direction == Gdk.ScrollDirection.SMOOTH:
                sens = -5 * ev.delta_y
            if sens:
                mettre(etat["v"] + sens)
            return True
        zone.connect("draw", peindre)
        zone.connect("button-press-event", pointer)
        zone.connect("motion-notify-event", pointer)
        zone.connect("scroll-event", molette)
        return self.ajouter(zone)

    def lien(self, titre, page):
        self.trait()
        ligne = Gtk.Box(height_request=28)
        ligne.pack_start(self.texte(titre, "fort"), True, True, 0)
        ligne.pack_end(image("caret-right-bold", 13, BLANC, self.bureau.echelle), False, False, 0)
        self.ajouter(self.bouton(ligne, lambda: self.partir("pontis-parametres", page), "lien"))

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
        self.tete("Wi-Fi", self.bascule(actif, lambda oui: self.glisser_puis(lambda: systeme.wifi_activer(oui))))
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
        self.tete("Bluetooth", self.bascule(actif, lambda oui: self.glisser_puis(lambda: systeme.bluetooth_activer(oui))))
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
            inter = self.bascule(econome, lambda oui: self.glisser_puis(lambda: systeme.lancer(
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
