"""Étape 2 : masque (étape 1) → squelette → traits d'un seul tenant, dans le repère du moteur
d'écriture (y vers le haut, hauteur de x = 1.0). Dépend de numpy, scikit-image et Pillow."""
import math
import numpy as np
from PIL import Image
from skimage.filters import gaussian
from skimage.morphology import skeletonize

T = 360
UNITE = T / 1.75           # pixels pour 1.0
VOISINS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def _voisins(p, pts):
    return [(p[0] + dy, p[1] + dx) for dy, dx in VOISINS if (p[0] + dy, p[1] + dx) in pts]


def _elaguer(pts, longueur):
    """Retire les petites barbes (≤ longueur pixels) qui partent d'une jonction."""
    for _ in range(3):
        retirer = set()
        for e in [p for p in pts if len(_voisins(p, pts)) == 1]:
            chemin, cur, prev = [e], e, None
            while True:
                suite = [q for q in _voisins(cur, pts) if q != prev and q not in chemin]
                if len(suite) != 1:
                    break
                prev, cur = cur, suite[0]; chemin.append(cur)
                if len(_voisins(cur, pts)) > 2:
                    break
            if len(_voisins(chemin[-1], pts)) > 2 and len(chemin) <= longueur:
                retirer.update(chemin[:-1])
        if not retirer:
            break
        pts = pts - retirer
    return pts


def _chemins(pts):
    deg = {p: len(_voisins(p, pts)) for p in pts}
    noeuds = [p for p in pts if deg[p] != 2]
    vus, res = set(), []
    for n in noeuds:
        for v in _voisins(n, pts):
            if (n, v) in vus:
                continue
            chemin, prev, cur = [n, v], n, v
            vus.add((n, v))
            while deg[cur] == 2:
                suite = [q for q in _voisins(cur, pts) if q != prev]
                if not suite:
                    break
                prev, cur = cur, suite[0]; chemin.append(cur)
            vus.add((cur, prev)); res.append(chemin)
    deja = {p for c in res for p in c}
    for p in pts - deja:                                  # boucles fermées (ㅇ, ○…)
        if p in deja:
            continue
        chemin, prev, cur = [p], None, p
        while True:
            suite = [q for q in _voisins(cur, pts) if q != prev and q not in chemin]
            if not suite:
                break
            prev, cur = cur, suite[0]; chemin.append(cur)
        chemin.append(p); deja.update(chemin); res.append(chemin)
    return res


def _rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    d = math.hypot(x2 - x1, y2 - y1) or 1e-9
    plus, idx = 0, 0
    for i in range(1, len(pts) - 1):
        dist = abs((y2 - y1) * pts[i][0] - (x2 - x1) * pts[i][1] + x2 * y1 - y2 * x1) / d
        if dist > plus:
            plus, idx = dist, i
    if plus > eps:
        return _rdp(pts[:idx + 1], eps)[:-1] + _rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]


def _simplifier(c, eps):
    """RDP ; une boucle fermée est coupée en deux, sinon elle s'effondrerait en un point."""
    poly = [(x, y) for y, x in c]
    if math.dist(poly[0], poly[-1]) < 3 and len(poly) > 10:
        m = len(poly) // 2
        return _rdp(poly[:m + 1], eps)[:-1] + _rdp(poly[m:], eps)
    return _rdp(poly, eps)


def traits_depuis_masque(chemin, rtl=False, elagage=14, flou_sigma=2.2):
    """Renvoie (largeur d'avance, traits) pour un masque de caractère."""
    from scipy import ndimage
    img = np.array(Image.open(chemin)) > 100
    flou = gaussian(img.astype(float), sigma=flou_sigma) > 0.5
    pts = {tuple(p) for p in zip(*np.nonzero(skeletonize(flou)))}
    pts = _elaguer(pts, elagage)
    brut = [c for c in _chemins(pts) if len(c) >= 8]
    ys, xs = np.nonzero(flou)
    gauche, droite = xs.min(), xs.max()
    traits = []
    # petits points isolés (points de l'arabe, de ‹ i ›…) : un trait minuscule au centre de la tache
    etiq, n = ndimage.label(flou)
    for i in range(1, n + 1):
        y, x = np.nonzero(etiq == i)
        if len(y) < 2500 and (y.max() - y.min()) < 0.2 * T and (x.max() - x.min()) < 0.2 * T:
            cx, cy = x.mean(), y.mean()
            traits.append([((cx - gauche) / UNITE + 0.12, (T * 1.05 - cy) / UNITE), ((cx - gauche) / UNITE + 0.125, (T * 1.05 - cy) / UNITE)])
    for c in brut:
        poly = _simplifier(c, 2.4)
        pts_u = [((x - gauche) / UNITE + 0.12, (T * 1.05 - y) / UNITE) for x, y in poly]
        cle = (lambda p: -p[0] - 0.3 * p[1]) if rtl else (lambda p: p[0] - p[1])
        if cle(pts_u[-1]) < cle(pts_u[0]):
            pts_u.reverse()
        traits.append(pts_u)
    if rtl:
        traits.sort(key=lambda t: (-t[0][0], -t[0][1]))
    else:
        traits.sort(key=lambda t: (-round(t[0][1] / 0.5), t[0][0]))
    largeur = (droite - gauche) / UNITE + 0.35
    return largeur, traits
