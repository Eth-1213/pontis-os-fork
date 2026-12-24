"""La corbeille du dock : on lâche des fichiers dessus, son couvercle s'ouvre et les papiers montent."""
import math
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

import dossiers

GONFLE = .18            # grossissement quand on la vise
OUVERTURE = ("", "-a1", "-a2", "-a3", "-a4", "-a5", "-a6")      # a5 dépasse un peu, a6 se pose
PAPIERS = ("-a6", "-p1", "-p2", "-p3", "-pleine")


def _vers(valeur, cible, pas):
    return min(cible, valeur + pas) if valeur < cible else max(cible, valeur - pas)


class Mouvement:
    """Ce que montre la corbeille, avancé image par image. Sans écran, pour les tests."""

    def __init__(self, pleine=False):
        self.pleine, self.vise = pleine, False
        self.couvercle = self.papiers = 1.0 if pleine else 0.0
        self.gonfle, self.rebond = 0.0, None      # rebond : secondes depuis la réception

    def recevoir(self):
        self.pleine, self.vise, self.rebond = True, False, 0.0

    def avancer(self, dt):
        """Avance de dt secondes. Renvoie False quand plus rien ne bouge."""
        ouvert = self.pleine or self.vise or self.papiers > 0
        self.couvercle = _vers(self.couvercle, 1.0 if ouvert else 0.0, dt / .3)
        # les papiers attendent que le couvercle soit ouvert
        cible = 1.0 if self.pleine and self.couvercle >= 1 else 0.0
        self.papiers = _vers(self.papiers, cible, dt / .35)
        self.gonfle = _vers(self.gonfle, GONFLE if self.vise else 0.0, dt * GONFLE / .18)
        if self.rebond is not None:
            self.rebond += dt
            if self.rebond >= .54:
                self.rebond = None
        repos = (self.couvercle == (1.0 if self.pleine or self.vise else 0.0) and
                 self.papiers == (1.0 if self.pleine else 0.0) and
                 self.gonfle == (GONFLE if self.vise else 0.0) and self.rebond is None)
        return not repos

    def image(self):
        if self.papiers > 0:
            return "pontis-corbeille" + PAPIERS[max(1, round(self.papiers * (len(PAPIERS) - 1)))]
        return "pontis-corbeille" + OUVERTURE[round(self.couvercle * (len(OUVERTURE) - 1))]

    def taille(self):
        """Grossissement à l'écran : gonflée quand on la vise, puis un rebond."""
        rebond = 0.0
        if self.rebond is not None and .2 < self.rebond < .54:
            rebond = .14 * math.sin(math.pi * (self.rebond - .2) / .34)
        return 1 + self.gonfle + rebond


def corbeille_pleine():
    """Vrai si la corbeille contient quelque chose."""
    try:
        contenu = Gio.File.new_for_uri("trash:///").enumerate_children("standard::name", 0, None)
    except GLib.Error:
        dossier = Gio.File.new_for_path(GLib.get_user_data_dir()).get_child("Trash").get_child("files")
        try:
            contenu = dossier.enumerate_children("standard::name", 0, None)
        except GLib.Error:
            return False
    plein = contenu.next_file(None) is not None
    contenu.close(None)
    return plein


def jeter(uris):
    """Met à la corbeille. Renvoie le nombre de fichiers partis."""
    partis = 0
    for uri in uris:
        chemin = Gio.File.new_for_uri(uri).get_path()
        if uri.startswith("trash:") or (chemin and dossiers.protege(chemin)):
            continue
        try:
            Gio.File.new_for_uri(uri).trash(None)
            partis += 1
        except GLib.Error as e:
            print(e.message, file=sys.stderr)
    return partis


class Corbeille:
    """Le dessin dans le dock. L'objet reste quand le dock est reconstruit : seul le dessin est refait."""

    def __init__(self, animer=True):
        self.mouvement = Mouvement(corbeille_pleine())
        self.animer, self.dessin, self.minuterie, self.avant = animer, None, None, 0
        self.images = {}
        self.suivis = []           # la corbeille de la session, et le dossier lui-même si le service manque
        for uri in ("trash:///", GLib.filename_to_uri(GLib.get_user_data_dir() + "/Trash/files", None)):
            try:
                suivi = Gio.File.new_for_uri(uri).monitor_directory(Gio.FileMonitorFlags.NONE, None)
                suivi.connect("changed", lambda *_: self.relire())
                self.suivis.append(suivi)
            except GLib.Error:
                pass

    def relire(self):
        plein = corbeille_pleine()
        if plein != self.mouvement.pleine:
            self.mouvement.pleine = plein
            self.bouger()

    def creer(self, taille):
        dessin = self.dessin = Gtk.DrawingArea()
        dessin.set_size_request(taille, taille)
        self.images = {}

        def place(w, a):      # le droit de dépasser un peu quand elle gonfle
            marge = a.width // 4
            r = Gdk.Rectangle()
            r.x, r.y, r.width, r.height = a.x - marge, a.y - 2 * marge, a.width + 2 * marge, a.height + 2 * marge
            w.set_clip(r)
        dessin.connect("size-allocate", place)
        dessin.connect("draw", self.dessiner)
        return dessin

    def cible(self, bouton):
        """Fait du bouton un endroit où lâcher des fichiers."""
        bouton.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("text/uri-list", 0, 0)],
                             Gdk.DragAction.MOVE | Gdk.DragAction.COPY)
        bouton.connect("drag-motion", lambda *_: self.viser(True) or False)
        bouton.connect("drag-leave", lambda *_: self.viser(False))

        def recu(_w, contexte, _x, _y, donnees, _info, instant):
            partis = jeter(donnees.get_uris())
            Gtk.drag_finish(contexte, partis > 0, False, instant)
            if partis:
                self.mouvement.recevoir()
                self.bouger()
        bouton.connect("drag-data-received", recu)

    def viser(self, oui):
        if self.mouvement.vise != oui:
            self.mouvement.vise = oui
            self.bouger()

    def bouger(self):
        if not self.animer:
            while self.mouvement.avancer(1):
                pass
        elif not self.minuterie:
            self.avant = GLib.get_monotonic_time()
            self.minuterie = GLib.timeout_add(16, self.pas)
        self.redessiner()

    def pas(self):
        t = GLib.get_monotonic_time()
        encore = self.mouvement.avancer((t - self.avant) / 1e6)
        self.avant = t
        self.redessiner()
        if not encore:
            self.minuterie = None
        return encore

    def redessiner(self):
        if self.dessin:
            parent = self.dessin.get_toplevel()
            parent.queue_draw()         # elle déborde de sa case : tout le dock se redessine

    def dessiner(self, w, cr):
        cote, echelle = w.get_allocated_width(), w.get_scale_factor()
        nom, gros = self.mouvement.image(), self.mouvement.taille()
        surface = self.images.get(nom)
        if surface is None:
            info = Gtk.IconTheme.get_default().lookup_icon_for_scale(nom, cote, echelle, Gtk.IconLookupFlags.FORCE_SIZE)
            if not info:
                return False
            surface = self.images[nom] = Gdk.cairo_surface_create_from_pixbuf(info.load_icon(), echelle, None)
        # elle grossit depuis son pied, comme posée sur le dock
        cr.translate(cote / 2, cote * 958 / 1024)
        cr.scale(gros, gros)
        cr.set_source_surface(surface, -cote / 2, -cote * 958 / 1024)
        cr.paint()
        return False
