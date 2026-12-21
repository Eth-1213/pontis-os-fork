"""Écriture manuscrite animée : un mot est tracé trait par trait, en « tube de verre ».

Pur calcul + dessin cairo, sans dépendance GTK. Les lettres viennent de glyphes_manuscrit
(généré par artwork/ecriture/generer.py).
"""
import math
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


def dessiner(cr, mot, debut, fin, hauteur_x, cx, cy, opacite=1.0):
    """Dessine la partie debut..fin du mot, centré en (cx, cy), `hauteur_x` pixels pour 1.0."""
    import cairo
    morceaux = mot.morceaux(debut, fin)
    if not morceaux:
        return
    ox = cx - (mot.xmin + mot.largeur / 2) * hauteur_x
    oy = cy + (mot.ymin + mot.ymax) / 2 * hauteur_x

    def tracer():
        for pts in morceaux:
            cr.move_to(ox + pts[0][0] * hauteur_x, oy - pts[0][1] * hauteur_x)
            for x, y in pts[1:]:
                cr.line_to(ox + x * hauteur_x, oy - y * hauteur_x)
    cr.save()
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    e = hauteur_x * 0.25                       # épaisseur du tube
    # ombre douce sous les lettres
    for k, (w, a) in enumerate(((1.9, 0.05), (1.5, 0.07), (1.15, 0.10))):
        cr.save(); cr.translate(0, hauteur_x * 0.06); tracer()
        cr.set_source_rgba(0.02, 0.03, 0.12, a * opacite); cr.set_line_width(e * w); cr.stroke(); cr.restore()
    # tube de verre : bord clair, cœur translucide, reflet fin
    cr.push_group()
    tracer(); cr.set_source_rgba(1, 1, 1, 0.92); cr.set_line_width(e); cr.stroke()
    cr.set_operator(cairo.OPERATOR_DEST_OUT)
    tracer(); cr.set_source_rgba(0, 0, 0, 0.62); cr.set_line_width(e * 0.62); cr.stroke()
    cr.set_operator(cairo.OPERATOR_OVER)
    cr.save(); cr.translate(-e * 0.12, -e * 0.16); tracer()
    cr.set_source_rgba(1, 1, 1, 0.55); cr.set_line_width(e * 0.14); cr.stroke(); cr.restore()
    cr.pop_group_to_source(); cr.paint_with_alpha(opacite)
    cr.restore()
