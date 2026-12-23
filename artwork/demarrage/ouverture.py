#!/usr/bin/env python3
"""Ouverture de la page de connexion : les grains jaillissent de la tête de la traînée,
et la page apparaît du centre vers les bords. Écrit des images transparentes, posées
par le thème SDDM sur la vraie page : elles ne dépendent ni du nom ni du fond. GPL-3.0."""
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import chargement as C

THEME = C.RACINE / "config/includes.chroot/usr/share/sddm/themes/pontis"
FOND = C.RACINE / "config/includes.chroot/usr/share/wallpapers/Pontis/pont.png"
W, H, DUREE, IPS = C.W, C.H, 1.0, 30
T0 = 6.2                                        # phase de la traînée au début
R = np.random.default_rng(31)
sm, cx, cy = C.smooth, C.cx, C.cy


def cible_couleurs():
    """La page, sans texte : les grains prennent ses couleurs en arrivant."""
    im = Image.open(FOND).convert("RGB")
    s = max(W/im.width, H/im.height)
    im = im.resize((round(im.width*s), round(im.height*s)), Image.LANCZOS).crop((0, 0, W, H))
    im = Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), .30)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((440, 72, 840, 286), 44, fill=(118, 128, 130))       # le verre de l'heure
    d.rounded_rectangle((470, 130, 810, 250), 40, fill=(235, 235, 235))       # les chiffres
    d.ellipse((596, 496, 684, 584), fill=(46, 196, 182))
    d.rounded_rectangle((500, 646, 780, 694), 24, fill=(130, 140, 142))
    d.ellipse((738, 652, 774, 688), fill=(255, 255, 255))
    return np.array(im, np.float32)/255


PAGE = cible_couleurs()
gx, gy = np.meshgrid(np.arange(280), np.arange(150))
TX = ((gx + R.random(gx.shape))*W/280).ravel()
TY = ((gy + R.random(gy.shape))*H/150).ravel()
NG = TX.size
rr, sw = R.random(NG), R.random(NG)
loin = lambda x, y: np.clip(np.hypot(x-cx, y-cy)/760, 0, 1)
D = loin(TX, TY)
DEP = .20*D + .14*R.random(NG)                  # départ de chaque grain, puis durée de son vol
VOL = .46 + .14*D + .05*R.random(NG)            # vols longs qui se chevauchent : un seul grand mouvement
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bruit = np.array(Image.fromarray((R.random((20, 32))*255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)/255
QUAND = np.clip(.34 + .5*loin(xx, yy) + .008*(bruit-.5), 0, .9).astype(np.float32)


def tete(u):
    th = C.angle(T0 + u*DUREE) + np.pi*.5
    x, y = np.cos(th)*232, np.sin(th)*232*.30
    c, s = np.cos(-.24), np.sin(-.24)
    return cx + x*c - y*s, cy + x*s + y*c + 8


HX, HY = tete(.05)                              # un seul point de départ : pas de trait dans le jet
SX, SY = HX + R.normal(0, 12, NG), HY + R.normal(0, 12, NG)
TEINTE = C.col + (C.hot - C.col)*(sw > .86)[:, None]
ARRIVEE = np.clip(PAGE[np.minimum(TY, H-1).astype(int), np.minimum(TX, W-1).astype(int)]*1.25 + .06, 0, 1)


def grains(u):
    buf = np.zeros((3, W*H))
    for retard, poids in ((0, 1.0), (.005, .6), (.01, .35)):
        q = u - retard
        v = np.clip((q-DEP)/VOL, 0, 1)
        f = v*v*(3 - 2*v)                       # part doucement, arrive doucement
        d = np.hypot(SX-cx, SY-cy) + 1e-3
        tour = np.sin(np.pi*f)*(6 + sw*18)
        X = SX*(1-f) + TX*f - (SY-cy)/d*tour
        Y = SY*(1-f) + TY*f + (SX-cx)/d*tour
        vie = sm((q-DEP)/.2)*(1 - sm((q-DEP-VOL)/.1))
        sel = vie > .01
        m = sm((f-.62)/.38)[:, None]
        c = (TEINTE*(1-m) + ARRIVEE*m)*(vie*poids*(.22 + .38*rr))[:, None]
        for dx, dy, w in ((0, 0, 1), (1, 0, .6), (0, 1, .6), (1, 1, .35)):
            C.splat(buf, X[sel]+dx, Y[sel]+dy, c[sel]*w)
    couche = np.clip(np.moveaxis(buf.reshape(3, H, W), 0, 2), 0, 1).astype(np.float32)
    halo = Image.fromarray((couche*255).astype(np.uint8)).resize((320, 200), Image.BOX)
    halo = np.array(halo.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR), np.float32)/255
    return np.clip(couche + halo*.55*(1 - sm((u-.8)/.2)), 0, 1)


def image(i):
    u = i/(DUREE*IPS)
    # la traînée s'éteint vite : sa tête se fond dans le jet, sans dessiner de trait
    comete = C.frame(T0 + u*DUREE, 0, 1 - sm(u/.45), 1 - sm(u/.55)).astype(np.float32)/255
    dev = sm((u-QUAND+.14)/.34)[..., None]
    g, fin = grains(u), sm((u-.93)/.07)
    # image finale = couleur + page * passage
    couleur = (1-fin)*(comete*(1-dev)*(1-g) + g)
    passage = (1-fin)*dev*(1 - g.mean(2, keepdims=True)) + fin
    alpha = np.clip(np.maximum(1-passage, couleur.max(2, keepdims=True)), 0, 1)
    rgba = np.concatenate([np.clip(couleur/np.maximum(alpha, 1/255), 0, 1), alpha], 2)
    im = Image.fromarray((rgba*255 + .5).astype(np.uint8), "RGBA").resize((960, 600), Image.LANCZOS)
    im.quantize(256, method=Image.Quantize.FASTOCTREE).save(THEME / "ouverture" / f"o{i}.png", optimize=True)


def flou():
    """La photo voilée puis floutée, pour le verre du champ de mot de passe."""
    im = Image.open(FOND).convert("RGB")
    im = im.resize((640, round(640*im.height/im.width)), Image.LANCZOS)
    im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), .30)
    im.filter(ImageFilter.GaussianBlur(7)).save(THEME / "flou.png", optimize=True)


if __name__ == "__main__":
    flou()
    with Pool() as p:
        p.map(image, range(int(DUREE*IPS)))
