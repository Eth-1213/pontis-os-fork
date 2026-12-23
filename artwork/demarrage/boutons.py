#!/usr/bin/env python3
"""Page d'installation (démarrage sur clé) : la boule qui tourne autour du P descend en jet et forme
les boutons. Écrit les images b0 à b54 (1,8 s), jouées par pontis-installation. GPL-3.0."""
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import chargement as C

SORTIE = C.RACINE / "config/includes.chroot/usr/share/pontis/installation"
W, H, sm = C.W, C.H, C.smooth
CADRE = (280, 150, 1000, 780)          # la partie de l'écran 1280×800 qui bouge (repris par pontis-installation)
T0, DUREE, IPS = 3.5 + 2.4, 1.8, 30    # part de l'image c72 après un tour complet : sans raccord
TURQUOISE, GRIS = (46, 196, 182, 255), (175, 175, 175, 255)


def police(nom, taille):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{nom}.otf", taille)


def boutons():
    fond = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grand = Image.new("RGBA", (W * 3, H * 3), (0, 0, 0, 0))
    ImageDraw.Draw(grand).rounded_rectangle((500 * 3, 616 * 3, 780 * 3, 676 * 3), 30 * 3, fill=TURQUOISE)
    fond.alpha_composite(grand.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(fond)
    d.text((640, 646), "Installer", font=police("Bold", 21), fill=(0, 0, 0, 255), anchor="mm")
    d.text((570, 736), "Redémarrer", font=police("Medium", 17), fill=GRIS, anchor="mm")
    d.text((722, 736), "Éteindre", font=police("Medium", 17), fill=GRIS, anchor="mm")
    return np.array(fond, np.float32) / 255


NET = boutons()
R = np.random.default_rng(7)
ys, xs = np.nonzero(NET[..., 3] > .5)


def tirer(masque, n):
    k = R.choice(np.nonzero(masque)[0], n)
    return xs[k], ys[k]


(ax, ay), (bx, by) = tirer(ys < 690, 7000), tirer(ys >= 690, 2600)
TX = np.concatenate([ax, bx]) + R.random(9600) - .5
TY = np.concatenate([ay, by]) + R.random(9600) - .5
N = TX.size
COL = NET[TY.round().astype(int), TX.round().astype(int), :3].copy()
COL[COL.sum(1) < .3] = NET[646, 520, :3]                  # sous le texte noir : la couleur du bouton
r1, r2, r3 = R.random(N), R.random(N), R.random(N)
n1, n2 = R.normal(size=N), R.normal(size=N)
BAS = np.arange(N) >= 7000


def tete(t):                                              # la tête de la comète (voir chargement.orbit)
    th = C.angle(t) + np.pi * .5
    x, y = np.cos(th) * 232, np.sin(th) * 232 * .30
    c, s = np.cos(-.24), np.sin(-.24)
    return C.cx + x * c - y * s, C.cy + x * s + y * c + 8


def vol(u):
    dep, dur = .38 * r1, .55 + .07 * r2
    hx, hy = tete(T0 + dep * DUREE)
    f = sm((u - dep) / dur)
    s = np.sin(np.pi * f)
    X = (hx + n1 * 7) * (1 - f) + TX * f + s * (r2 - .5) * 90
    Y = (hy + n2 * 7) * (1 - f) + TY * f + s * (30 + 40 * r3)
    teinte = C.col + (C.hot - C.col) * (r3 > .85)[:, None]
    m = sm((f - .55) / .45)[:, None]
    return X, Y, sm((u - dep) / .08), teinte * (1 - m) + COL * m, f


def image(i):
    u = i / (DUREE * IPS)
    fond = C.frame(T0 + i / IPS, 0, float(1 - sm(u / .6)), 1).astype(np.float32) / 255
    net = float(sm((u - .8) / .2))
    buf = np.zeros((3, W * H))
    for retard, poids in ((0, 1.0), (.008, .45), (.016, .22)):          # flou de mouvement
        X, Y, vie, c, f = vol(u - retard)
        sel = (vie > .01) & ((retard == 0) | (f < .98))
        c = (c * (vie * poids * np.where(BAS, .4, 1.0) * (.34 + .3 * r2))[:, None])[sel]
        for dx, dy, w in ((0, 0, 1), (1, 0, .6), (0, 1, .6), (1, 1, .35)):
            C.splat(buf, X[sel] + dx, Y[sel] + dy, c * w)
    g = np.clip(np.moveaxis(buf.reshape(3, H, W), 0, 2), 0, 1).astype(np.float32)
    halo = np.array(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    fond = np.clip(fond + (g + halo * .5) * (1 - net), 0, 1)
    al = NET[..., 3:] * net
    fond = fond * (1 - al) + NET[..., :3] * al
    im = Image.fromarray((fond * 255 + .5).astype(np.uint8), "RGB").crop(CADRE)
    im.quantize(256, dither=Image.Dither.NONE).save(SORTIE / f"b{i}.png", optimize=True)


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    with Pool() as p:
        p.map(image, range(int(DUREE * IPS) + 1))
