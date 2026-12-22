"""Écriture manuscrite animée : un mot est tracé trait par trait, en lettres de verre laiteux.

Pur calcul + dessin cairo, sans dépendance GTK. Les lettres viennent de glyphes_manuscrit
(généré par artwork/ecriture/generer.py) et, pour les mots latins, de lettres_rondes.
"""
import math
import lettres_rondes
from glyphes_manuscrit import GLYPHES

PENTE = 0.16          # inclinaison de l'écriture (cisaillement horizontal)
PAS = 0.025           # pas d'échantillonnage du tracé lissé (en hauteurs de x)


def lisser(points, pas=PAS):
    """Catmull-Rom centripète sur une suite de points, ré-échantillonnée régulièrement."""
    if len(points) == 1:
        return [points[0]]
    p = [points[0]] + list(points) + [points[-1]]
    sortie = [points[0]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(math.dist(p1, p2) / pas))
        for k in range(1, n + 1):
            t = k / n; t2 = t * t; t3 = t2 * t
            sortie.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                       + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return sortie


class Mot:
    """Tracé d'un mot : traits lissés + longueurs cumulées (pour dessiner « jusqu'à tel point »)."""

    def __init__(self, texte):
        self.texte = texte
        self.traits = []          # chaque trait : liste de (x, y)
        self.rond = lettres_rondes.couvre(texte)
        if self.rond:
            self.traits = lettres_rondes.traits(texte)
        else:
            x = 0.0
            # un mot peut être un glyphe à lui seul (arabe : lettres liées, écriture de droite à gauche)
            for c in ([texte] if texte in GLYPHES else texte.lower()):
                adv, traits = GLYPHES.get(c, GLYPHES[" "])
                for t in traits:
                    pts = lisser([(x + px + PENTE * py, py) for px, py in t])
                    if len(pts) == 1 or sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) < 0.03:  # un point : on lui donne une longueur
                        pts = [pts[0], (pts[0][0] + 0.001, pts[0][1])]
                    self.traits.append(pts)
                x += adv
        self.largeur = max([p[0] for t in self.traits for p in t] + [0.1]) - min([p[0] for t in self.traits for p in t] + [0])
        self.xmin = min([p[0] for t in self.traits for p in t] + [0])
        ys = [p[1] for t in self.traits for p in t] or [0, 1]
        self.ymin, self.ymax = min(ys), max(ys)
        self.longueurs = [sum(math.dist(t[i], t[i + 1]) for i in range(len(t) - 1)) for t in self.traits]
        self.total = sum(self.longueurs) or 1.0

    def morceaux(self, debut, fin):
        """Segments de trait à dessiner entre les abscisses curvilignes debut..fin (0..1)."""
        a, b = debut * self.total, fin * self.total
        base, res = 0.0, []
        for t, L in zip(self.traits, self.longueurs):
            if base + L >= a and base <= b:
                pts, d = [], base
                for i in range(len(t)):
                    if i:
                        d += math.dist(t[i - 1], t[i])
                    if a <= d <= b:
                        pts.append(t[i])
                if len(pts) >= 1:
                    res.append(pts)
            base += L
        return res


def lissage_temps(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def phase(t, ecriture=1.25, tenue=2.0, effacement=0.8):
    """(début, fin) de la partie visible du mot, t secondes après le début de son écriture.
    Il s'écrit, reste affiché, puis s'efface depuis le début (comme dans l'écran d'accueil de macOS).
    None quand le mot n'est plus visible."""
    if t < 0 or t >= ecriture + tenue + effacement:
        return None
    fin = lissage_temps(t / ecriture)
    debut = lissage_temps((t - ecriture - tenue) / effacement)
    return debut, fin


def dessiner(cr, mot, debut, fin, hauteur_x, cx, cy, fond=None, opacite=1.0):
    """Dessine la partie debut..fin du mot en verre laiteux, centré en (cx, cy), `hauteur_x` pixels pour 1.0.
    `fond` = (surface, x, y) : le paysage flouté, vu à travers les lettres."""
    import cairo
    morceaux = mot.morceaux(debut, fin)
    if not morceaux or fin - debut <= .001:
        return
    h = hauteur_x
    ox = cx - (mot.xmin + mot.largeur / 2) * h
    # les mots ronds partagent la même ligne de base ; les autres sont centrés sur leur hauteur
    oy = cy + (.5 if mot.rond else (mot.ymin + mot.ymax) / 2) * h
    e = h * (.32 if mot.rond else .2)          # épaisseur du trait (plus fin pour les caractères denses)
    haut, bas = oy - mot.ymax * h, oy - mot.ymin * h

    def trait(largeur, dx=0.0, dy=0.0):
        cr.new_path()
        for pts in morceaux:
            cr.move_to(ox + dx + pts[0][0] * h, oy + dy - pts[0][1] * h)
            for x, y in pts[1:] or pts:
                cr.line_to(ox + dx + x * h, oy + dy - y * h)
        cr.set_line_width(largeur); cr.stroke()

    def degrade(y0, y1, *arrets):
        g = cairo.LinearGradient(0, y0, 0, y1)
        for position, r, v, b, a in arrets:
            g.add_color_stop_rgba(position, r, v, b, a)
        return g
    cr.save()
    cr.rectangle(ox + mot.xmin * h - e * 2, haut - e * 2, mot.largeur * h + e * 4, bas - haut + e * 4); cr.clip()
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.push_group()
    for largeur, a in ((1.45, .05), (1.15, .09)):                      # ombre portée
        cr.set_source_rgba(.03, .05, .14, a); trait(e * largeur, 0, h * .07)
    # corps : le paysage flouté derrière un voile blanc
    cr.push_group()
    if fond:
        cr.set_source_surface(*fond)
    else:
        cr.set_source_rgb(.6, .65, .72)
    trait(e)
    cr.set_operator(cairo.OPERATOR_ATOP)
    cr.set_source(degrade(haut, bas, (0, 1, .97, .93, .62), (1, .93, .95, 1, .5))); cr.paint()
    cr.push_group()                                                    # creux en bas à droite
    cr.set_source_rgb(.12, .1, .18); trait(e * 1.02)
    cr.set_operator(cairo.OPERATOR_DEST_OUT); cr.set_source_rgb(0, 0, 0); trait(e * .86, -e * .09, -e * .11)
    cr.pop_group_to_source(); cr.paint_with_alpha(.34)
    for i in range(3):                                                 # lumière en haut à gauche
        cr.set_source_rgba(1, 1, 1, .19); trait(e * (.64 - .2 * i), -e * (.07 + .025 * i), -e * (.11 + .034 * i))
    cr.pop_group_to_source(); cr.paint()
    cr.push_group()                                                    # liseré brillant
    cr.set_source_rgb(1, 1, 1); trait(e)
    cr.set_operator(cairo.OPERATOR_DEST_OUT); cr.set_source_rgb(0, 0, 0); trait(max(1, e - 2.6))
    cr.set_operator(cairo.OPERATOR_IN)
    cr.set_source(degrade(haut, bas, (0, 1, .96, .9, 1), (.55, 1, 1, 1, .35), (1, 1, 1, 1, .75))); cr.paint()
    cr.pop_group_to_source(); cr.paint_with_alpha(.8)
    cr.push_group()                                                    # éclat au sommet des boucles
    for i in range(2):
        cr.set_source_rgba(1, .95, .86, .45); trait(e * (.48 - .24 * i), 0, -e * .2)
    cr.set_operator(cairo.OPERATOR_DEST_IN)
    cr.set_source(degrade(haut, haut + (bas - haut) * .4, (0, 0, 0, 0, 1), (1, 0, 0, 0, 0))); cr.paint()
    cr.pop_group_to_source(); cr.paint_with_alpha(.9)
    cr.pop_group_to_source(); cr.paint_with_alpha(opacite)
    cr.restore()
