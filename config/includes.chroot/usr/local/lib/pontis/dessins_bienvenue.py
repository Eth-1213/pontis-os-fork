"""Dessins cairo de l'assistant de bienvenue : orbite des langues, globe à points, symbole Wi-Fi en tubes, jeton du profil.

Chaque fonction `dessiner_*` ne dépend que de ses arguments : `p` (0 → 1) est l'avancement de
l'animation d'ouverture, 1 = image fixe.
"""
import math
from pathlib import Path

import cairo

TURQUOISE, NUIT, CORAIL = (.18, .77, .71), (.055, .07, .19), (.86, .30, .28)
# centre approximatif (longitude, latitude) de chaque région proposée
CENTRES = {"FR": (2, 46), "BE": (4.5, 50.6), "CH": (8, 47), "CA": (-100, 56), "LU": (6, 49.8), "DE": (10, 51),
           "AT": (14, 47.5), "ES": (-4, 40), "IT": (12.5, 42.5), "PT": (-8, 39.5), "GB": (-2, 54), "IE": (-8, 53),
           "US": (-98, 39), "MX": (-102, 23.5), "BR": (-52, -10), "SE": (16, 62), "RU": (60, 58)}


def doux(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ressort(x, force=1.7):
    x = max(0.0, min(1.0, x))
    return 1 + (force + 1) * (x - 1) ** 3 + force * (x - 1) ** 2


def lire_terres(chemin):
    """Points « terre » en coordonnées cartésiennes ; liste vide si le fichier manque (globe sans continents)."""
    points = []
    try:
        for ligne in Path(chemin).read_text().split("\n"):
            if ligne:
                lo, la = (math.radians(float(v)) for v in ligne.split())
                points.append((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
    except (OSError, ValueError):
        pass
    return points


def tourner_vers(depart, arrivee, k):
    """Interpole (longitude, latitude) par le plus court chemin."""
    dlon = (arrivee[0] - depart[0] + 180) % 360 - 180
    return depart[0] + dlon * k, depart[1] + (arrivee[1] - depart[1]) * k


def dessiner_globe(cr, w, h, terres, vue, cible):
    """`vue` = (longitude, latitude) au centre ; `cible` = point marqué (None : aucun)."""
    cx, cy = w / 2, h / 2; R = min(w, h) / 2 * .88
    halo = cairo.RadialGradient(cx, cy, R * .9, cx, cy, R * 1.12)
    halo.add_color_stop_rgba(0, *TURQUOISE, .35); halo.add_color_stop_rgba(1, *TURQUOISE, 0)
    cr.set_source(halo); cr.arc(cx, cy, R * 1.12, 0, 2 * math.pi); cr.fill()
    mer = cairo.RadialGradient(cx - R * .35, cy - R * .4, R * .1, cx, cy, R)
    mer.add_color_stop_rgb(0, .17, .30, .52); mer.add_color_stop_rgb(1, .04, .07, .19)
    cr.set_source(mer); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.fill()
    cr.save(); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.clip()
    l0, f0 = math.radians(vue[0]), math.radians(vue[1])
    cl, sl, cf, sf = math.cos(-l0), math.sin(-l0), math.cos(f0), math.sin(f0)

    def projeter(ax, ay, az):
        x1 = ax * cl - ay * sl
        return ax * sl + ay * cl, az * cf - x1 * sf, x1 * cf + az * sf      # droite, haut, vers nous

    for point in terres:
        x, y, z = projeter(*point)
        if z <= .02:
            continue
        lum = .3 + .7 * z
        cr.set_source_rgba(.55 + .45 * lum, .8 + .2 * lum, .85 + .15 * lum, .25 + .75 * z)
        cr.arc(cx + R * x, cy - R * y, max(.8, R * .019 * (.45 + .55 * z)), 0, 2 * math.pi); cr.fill()
    if cible:
        lo, la = math.radians(cible[0]), math.radians(cible[1])
        x, y, z = projeter(math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
        if z > .05:
            px, py = cx + R * x, cy - R * y
            cr.set_source_rgba(*TURQUOISE, .55); cr.set_line_width(2); cr.arc(px, py, 11, 0, 2 * math.pi); cr.stroke()
            cr.set_source_rgb(1, 1, 1); cr.arc(px, py, 5.5, 0, 2 * math.pi); cr.fill()
            cr.set_source_rgb(*TURQUOISE); cr.arc(px, py, 3.5, 0, 2 * math.pi); cr.fill()
    reflet = cairo.RadialGradient(cx - R * .4, cy - R * .5, 0, cx - R * .4, cy - R * .5, R * .8)
    reflet.add_color_stop_rgba(0, 1, 1, 1, .2); reflet.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(reflet); cr.paint(); cr.restore()
    cr.set_source_rgba(*TURQUOISE, .8); cr.set_line_width(1.5); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.stroke()


SALUTATIONS = {"fr": "Bonjour", "en": "Hello", "de": "Hallo", "es": "Hola", "it": "Ciao", "pt": "Olá", "sv": "Hej",
               "ru": "Привет", "ja": "こんにちは", "zh": "你好", "ko": "안녕하세요", "ar": "مرحبا"}
TEINTES = (TURQUOISE, (0, 0, 0), (.925, .44, .353))
TEINTES_SOMBRE = (TURQUOISE, (1, 1, 1), (.925, .44, .353))   # sur fond noir : bulle blanche, mot noir


def _trace_bulle(cr, mot, couleur, queue):
    """Bulle centrée en (0, 0), 148×64, avec sa queue et son ombre douce (aucun contour)."""
    from gi.repository import Pango, PangoCairo

    def forme(dy=0):
        r, l, h = 22, 74, 32
        cr.new_path()
        cr.arc(l - r, -h + r + dy, r, -math.pi / 2, 0); cr.arc(l - r, h - r + dy, r, 0, math.pi / 2)
        cr.arc(-l + r, h - r + dy, r, math.pi / 2, math.pi); cr.arc(-l + r, -h + r + dy, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        sens = [(46, h - 4), (50, h + 16), (20, h - 2)][::1 if queue > 0 else -1]     # même sens que le corps, sinon trou
        cr.move_to(queue * sens[0][0], sens[0][1] + dy)
        for x, y in sens[1:]:
            cr.line_to(queue * x, y + dy)
        cr.close_path()
    for i in range(1, 5):
        forme(i * 1.6); cr.set_source_rgba(.1, .14, .35, .035); cr.fill()
    cr.set_source_rgb(*couleur); forme(); cr.fill()
    mise = PangoCairo.create_layout(cr); police = Pango.FontDescription("Inter Bold")
    taille = 27
    while True:
        police.set_absolute_size(taille * Pango.SCALE); mise.set_font_description(police); mise.set_text(mot, -1)
        large, haut = mise.get_pixel_size()
        if large <= 124 or taille <= 12:
            break
        taille -= 1
    cr.set_source_rgb(*((0, 0, 0) if couleur == (1, 1, 1) else (1, 1, 1)))
    cr.move_to(-large / 2, -haut / 2); PangoCairo.show_layout(cr, mise)


OUVERTURE_LANGUES = 1.15      # durée (s) de l'ouverture de la page Langue


def _borne(x):
    return max(0.0, min(1.0, x))


def _sortie(x):
    return 1 - (1 - _borne(x)) ** 3


def _elan(x, force):
    """De 0 à 1 en dépassant un peu l'arrivée."""
    x = _borne(x) - 1
    return 1 + x * x * ((force + 1) * x + force)


def place_langue(r):
    """(x, y, échelle, opacité) d'une bulle à `r` crans de la langue choisie, dans un carré de 206 unités.
    Devant en bas, les voisines en haut de chaque côté ; en tournant elles s'écartent et rétrécissent
    pour se contourner sans jamais se toucher."""
    u, cote = abs(r), -1 if r < 0 else 1
    if u <= 1:
        arrondi = math.sin(math.pi * u)
        return (cote * (58 * u + 20 * arrondi), 44 - 88 * u, .96 - .44 * u - .19 * arrondi, 1 - .4 * u)
    v = min(1, u - 1)     # au-delà de la voisine : part derrière et s'efface
    return (cote * 58 * (1 - .45 * v), -44 - 30 * v, .52 - .2 * v, .6 * max(0, 1 - 1.6 * v))


def _bulle(cr, code, indice, x, y, echelle, opacite, teintes=TEINTES):
    if opacite <= .01 or echelle <= .02:
        return
    cr.save(); cr.translate(x, y); cr.scale(echelle, echelle)
    cr.push_group()
    _trace_bulle(cr, SALUTATIONS.get(code, code), teintes[indice % 3], -1 if indice % 2 else 1)
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1, opacite)); cr.restore()


def dessiner_langues(cr, w, h, codes, position, p=1.0, sombre=False):
    """Orbite des langues : celle d'indice `position` (réel) est devant. `p` < 1 : ouverture, la bulle
    choisie apparaît au centre puis les deux voisines en jaillissent."""
    n = len(codes)
    teintes = TEINTES_SOMBRE if sombre else TEINTES
    cr.save(); cr.translate(w / 2, h / 2); cr.scale(min(w, h) / 206, min(w, h) / 206)
    if p < 1:
        t, devant = p * OUVERTURE_LANGUES, int(round(position)) % n
        _, bas, taille, _ = place_langue(0)
        for r, delai in ((-1, .5), (1, .6)):
            x, y, s, a = place_langue(r)
            u = (t - delai) / .55
            if u > 0:
                k, i = _elan(u, 1.1), (devant + r) % n
                _bulle(cr, codes[i], i, x * k, (bas - 12) + (y - bas + 12) * k,
                       s * (.3 + .7 * _borne(u * 1.5)), a * _borne(u * 1.6), teintes)
        u = t / .55
        serre = 1 - .1 * math.sin(math.pi * _borne((t - .45) / .3))
        _bulle(cr, codes[devant], devant, 0, bas * _sortie((t - .45) / .5), taille * _elan(u, 1.6) * serre,
               _borne(u * 3), teintes)
    else:
        visibles = []
        for i, code in enumerate(codes):
            r = (i - position + n / 2) % n - n / 2
            if abs(r) < 2:
                visibles.append((abs(r), r, i, code))
        for _, r, i, code in sorted(visibles, reverse=True):     # les plus éloignées d'abord
            _bulle(cr, code, i, *place_langue(r), teintes)
    cr.restore()


WIFI_RAYONS = (30, 56, 82)
# boule puis arcs, du foncé au clair
WIFI_ETAGES = ((.08, .52, .49), (.12, .66, .61), TURQUOISE, (.42, .85, .80))
WIFI_ROUGES = ((.62, .22, .17), (.79, .31, .23), CORAIL, (.96, .63, .55))


WIFI_VERTS = ((.05, .45, .24), (.08, .60, .30), (.13, .73, .37), (.42, .85, .57))
# pendant la connexion les trois arcs tournent autour de la boule, puis se reposent à leur place
WIFI_VITESSES = (0.0, 9.5, -7.0, 5.0)    # radians par seconde
WIFI_LANCER = 0.4                        # mise en route
WIFI_TOUR_MIN = 1.2                      # on voit tourner même si la connexion est immédiate
WIFI_ARRET = 0.9                         # durée pour se poser


def teintes_wifi(etat):
    return {"erreur": WIFI_ROUGES, "ok": WIFI_VERTS}.get(etat, WIFI_ETAGES)


def rotation_wifi(t, arret=None):
    """(angles, couleur) à l'instant `t` ; `arret` : moment où la réponse est connue.
    couleur : 0 à 1 vers la couleur du résultat."""
    def lancee(v, x):
        return v * x * x / (2 * WIFI_LANCER) if x < WIFI_LANCER else v * (x - WIFI_LANCER / 2)

    if arret is None or t <= arret:
        return [lancee(v, t) for v in WIFI_VITESSES], 0.0
    ecoule = min(t - arret, WIFI_ARRET)
    u = ecoule / WIFI_ARRET
    angles = []
    for v in WIFI_VITESSES:
        depart = abs(lancee(v, arret))
        but = math.ceil((depart + math.pi) / (2 * math.pi)) * 2 * math.pi if v else 0.0
        a = ((2 * u ** 3 - 3 * u * u + 1) * depart + (u ** 3 - 2 * u * u + u) * abs(v) * WIFI_ARRET
             + (3 * u * u - 2 * u ** 3) * but)
        angles.append(math.copysign(a, v))
    return angles, _borne((ecoule - (WIFI_ARRET - .5)) / .5)


def _morceau_wifi(cr, i, echelle, dx=0.0, dy=0.0, largeur=18):
    """Trace le morceau i du symbole (0 = la boule, 1 à 3 = les arcs), centre des arcs en (0, 0)."""
    cr.new_path()
    if i == 0:
        cr.arc(dx, dy, 14 * echelle, 0, 2 * math.pi); cr.fill()
    else:
        cr.set_line_width(largeur); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.arc(dx, dy, WIFI_RAYONS[i - 1] * echelle, math.radians(-137), math.radians(-43)); cr.stroke()


def dessiner_wifi(cr, w, h, p=1.0, etat="repos", secousse=0.0, saut=0.0, tour=None):
    """Symbole « à étages » : les arcs flottent les uns au-dessus des autres, chacun avec son ombre
    (aucune ombre au sol). `etat` : repos, erreur (rouge) ou ok (vert).
    `tour` : (angles, couleurs) pendant la rotation de connexion.
    La boule est au milieu de la zone et n'en bouge pas : les arcs ont la place de tourner autour."""
    k = min(w, h) / 206
    cr.save(); cr.translate(w / 2 + secousse * k, h / 2); cr.scale(k, k)
    angles, teintes = tour or ((0, 0, 0, 0), teintes_wifi(etat))
    cr.translate(0, -saut)
    for i in range(4):
        t = p * 1.1 - .12 * i
        g = ressort(t / .45)
        opacite = _borne(t * 5)
        if opacite <= 0 or g <= .02:
            continue
        leve = (1 - doux(_borne(t / .7))) * 18

        def couche(dy):
            cr.save(); cr.translate(0, dy); cr.rotate(angles[i]); _morceau_wifi(cr, i, g); cr.restore()
        cr.push_group()
        for decalage, a in ((9, .05), (6, .07), (3, .09)):
            cr.set_source_rgba(.03, .18, .2, a); couche(decalage - leve * .3 + 2)
        cr.set_source_rgb(*teintes[i]); couche(-leve)
        cr.pop_group_to_source(); cr.paint_with_alpha(opacite)
    cr.restore()


def dessiner_cadenas(cr, w, h):
    """Réseau protégé : cadenas plein turquoise."""
    k = min(w / 72, h / 94)
    cr.save(); cr.translate(w / 2, h / 2); cr.scale(k, k); cr.translate(0, 1)
    cr.set_source_rgb(*TURQUOISE); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(13)
    cr.new_path(); cr.move_to(-20, 0); cr.line_to(-20, -20); cr.arc(0, -20, 20, math.pi, 2 * math.pi); cr.line_to(20, 0); cr.stroke()
    cr.new_path()
    for x, y, a in ((21, 7, -90), (21, 31, 0), (-21, 31, 90), (-21, 7, 180)):
        cr.arc(x, y, 13, math.radians(a), math.radians(a + 90))
    cr.close_path(); cr.fill()
    cr.set_source_rgb(.984, .984, .992)
    cr.arc(0, 16, 7, 0, 2 * math.pi); cr.fill()
    cr.set_line_width(6); cr.move_to(0, 16); cr.line_to(0, 28); cr.stroke()
    cr.restore()


def dessiner_force(cr, w, h, niveau):
    """Puissance d'un réseau : le même symbole en petit ; boule et arcs colorés jusqu'à `niveau` (1 à 4)."""
    k = min(w / 150, h / 112)
    cr.save(); cr.translate(w / 2, h / 2); cr.scale(k, k); cr.translate(0, 40)
    for i in range(4):
        cr.set_source_rgba(*(WIFI_ETAGES[i] + (1,) if i < niveau else (.5, .5, .5, .35)))
        _morceau_wifi(cr, i, 1.0, largeur=17)
    cr.restore()


def dessiner_silhouette(cr, x, y, r):
    """Personne neutre : disque gris clair, tête et épaules arrondies blanches."""
    cr.save(); cr.arc(x, y, r, 0, 2 * math.pi); cr.clip()
    fond = cairo.LinearGradient(x, y - r, x, y + r)
    fond.add_color_stop_rgb(0, .886, .902, .941); fond.add_color_stop_rgb(1, .745, .776, .839)
    cr.set_source(fond); cr.paint()
    cr.set_source_rgb(1, 1, 1); cr.arc(x, y - r * .26, r * .34, 0, 2 * math.pi); cr.fill()
    gauche, droite, haut, c = x - r * .66, x + r * .66, y + r * .20, r * .60
    cr.new_sub_path(); cr.arc(droite - c, haut + c, c, -math.pi / 2, 0); cr.line_to(droite, y + r * 1.2)
    cr.line_to(gauche, y + r * 1.2); cr.arc(gauche + c, haut + c, c, math.pi, 3 * math.pi / 2); cr.close_path(); cr.fill()
    cr.restore()


JETON_BIAIS = math.asin(.4)      # au repos le jeton est un peu de biais : sa tranche se voit à gauche


def dessiner_jeton(cr, w, h, face, p=1.0, tour=1.0):
    """Jeton épais qui fait un tour complet sur lui-même, l'avatar devant et un dos vide ;
    `face(cr, x, y, r)` le dessine. `p` : ouverture de la page ; `tour` 0 → 1 : un tour (nouvel avatar)."""
    angle = ((1 - _borne(p)) ** 2 + (1 - doux(tour))) * 2 * math.pi + JETON_BIAIS
    co, si = math.cos(angle), math.sin(angle)
    cx, cy, R = w / 2, h / 2 - h * .03, min(w, h) * .38
    ombre = cairo.RadialGradient(cx, cy + R * 1.22, 0, cx, cy + R * 1.22, R * .8)
    ombre.add_color_stop_rgba(0, .1, .14, .35, .22); ombre.add_color_stop_rgba(1, .1, .14, .35, 0)
    cr.save(); cr.translate(0, cy + R * 1.22); cr.scale(1, .2); cr.translate(0, -(cy + R * 1.22))
    cr.set_source(ombre); cr.arc(cx, cy + R * 1.22, R * .8, 0, 2 * math.pi); cr.fill(); cr.restore()
    largeur = max(.03, min(1.0, abs(co) / math.cos(JETON_BIAIS)))
    demi = R * .15 * si                                   # décalage des deux faces : l'épaisseur
    devant, derriere = (cx + demi, cx - demi) if co >= 0 else (cx - demi, cx + demi)

    def ovale(x, rayon):
        cr.save(); cr.translate(x, cy); cr.scale(largeur, 1); cr.new_path(); cr.arc(0, 0, rayon, 0, 2 * math.pi); cr.restore()

    pas = 28
    for i in range(pas):                                  # la tranche, de la face cachée vers la face visible
        k = i / pas
        ovale(derriere + (devant - derriere) * k, R); cr.set_source_rgb(.07, .42 + .14 * k, .40 + .13 * k); cr.fill()
    ovale(devant, R); cr.set_source_rgb(*TURQUOISE); cr.fill()
    cr.save(); ovale(devant, R * .86); cr.clip()
    if co < 0:                                            # le dos, sans rien dessus
        cr.set_source_rgb(.35, .84, .78); cr.paint()
    else:
        visible = _borne((co - .12) / .3)                 # de profil, l'avatar s'efface au lieu de s'écraser
        if visible > 0:
            cr.translate(devant, cy); cr.scale(largeur, 1)
            cr.push_group(); face(cr, 0, 0, R * .86); cr.pop_group_to_source(); cr.paint_with_alpha(visible)
    cr.restore()
    ombrage = .30 * (1 - largeur)                         # la face s'assombrit en se détournant
    if ombrage > 0:
        ovale(devant, R); cr.set_source_rgba(0, .12, .12, ombrage); cr.fill()
