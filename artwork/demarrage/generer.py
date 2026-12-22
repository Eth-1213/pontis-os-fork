#!/usr/bin/env python3
"""Prépare l'animation de démarrage de Pontis OS : un point explose, les grains forment une sphère, puis le P.

    python3 artwork/demarrage/generer.py

Écrit les grains que lit notre moteur (config/includes.chroot/usr/local/src/pontis-demarrage.c, où se
trouve le mouvement), le logo de Plymouth et les fonds des menus de démarrage.
Nécessite numpy et Pillow, qui ne servent pas sur l'ISO. Création originale, GPL-3.0."""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw

RACINE = pathlib.Path(__file__).resolve().parents[2]
SYSTEME = RACINE / "config/includes.chroot"
DONNEES = SYSTEME / "usr/local/share/pontis/demarrage"
PLYMOUTH = SYSTEME / "usr/share/plymouth/themes/pontis"

Z = 2.25                        # unités de la scène -> pixels en 1920x1200
CX, CY = 960, 600
N = 40000                       # nombre de grains
K = 205 / 69                    # taille du P

# --- le tracé du P -------------------------------------------------------------------------
def chemin():
    p = [(23, 86), (23, 17), (54, 17)]
    for i in range(1, 41):
        t = -math.pi/2 + math.pi*i/40
        p.append((54 + 23*math.cos(t), 40 + 23*math.sin(t)))
    p.append((48, 63))
    for i in range(1, 31):
        t = math.pi/2 + math.pi*i/30
        p.append((48 + 11*math.cos(t), 52 + 11*math.sin(t)))
    return np.array(p + [(63, 41)], float)

TRACE = chemin()
LONGUEURS = np.r_[0, np.cumsum(np.hypot(*np.diff(TRACE, axis=0).T))]

def sur_trace(u):
    return np.c_[np.interp(u*LONGUEURS[-1], LONGUEURS, TRACE[:, 0]), np.interp(u*LONGUEURS[-1], LONGUEURS, TRACE[:, 1])]

def en_scene(q):
    return np.c_[CX + (q[:, 0]-49)*K, CY + (q[:, 1]-51.5)*K]

def masque_logo(l, h, z):
    """Le P blanc centré, lissé, en valeurs 0..1 ; z = pixels par unité de scène."""
    im = Image.new("L", (l*4, h*4)); d = ImageDraw.Draw(im); r = 16*K*z
    for x, y in ((en_scene(sur_trace(np.linspace(0, 1, 1500))) - [CX, CY])*z + [l/2, h/2])*4:
        d.ellipse((x-r, y-r, x+r, y+r), fill=255)
    return np.asarray(im.resize((l, h), Image.LANCZOS), float) / 255


# --- les grains (graines fixes : le rendu est reproductible) -------------------------------
R = np.random.default_rng(7)
_u = np.sort(R.random(N)); _c = sur_trace(_u); _a = R.random(N)*2*math.pi; _q = np.sqrt(R.random(N))*3.7
BUT = en_scene(np.c_[_c[:, 0]+_q*np.cos(_a), _c[:, 1]+_q*np.sin(_a)])      # place de chaque grain dans le P
A = R.random(N); R.random(N); D = R.random(N); G = R.normal(size=(N, 3))
TEINTE = (R.random(N) < .6)[:, None]*1.; ECLAT = .55 + .75*R.random(N)**2
FILS = R.normal(size=(110, 3)); FILS /= np.linalg.norm(FILS, axis=1)[:, None]
LONG = R.uniform(.55, 1, 110); FIL = R.integers(0, 110, N)
R = np.random.default_rng(11); R.uniform(-1, 1, (N, 3)); RETARD = R.random(N)
R = np.random.default_rng(33); R.uniform(-1, 1, (N, 3)); _f = R.normal(size=(N, 3)); _d = _f / np.linalg.norm(_f, axis=1)[:, None]
NUAGE = _f*[430, 300, 330]*(.86 + .20*np.sin(2.6*_d[:, 0]+1.1)*np.cos(2.9*_d[:, 1]-.6)
                            + .12*np.sin(4.3*_d[:, 2]+2.2*_d[:, 0]) + .22*(R.random(N)-.5))[:, None]
VITESSE = R.uniform(.62, 1.45, N)


def grains():
    """18 nombres par grain : place dans le P, hasards, couleur, nuage de l'explosion, filament."""
    t = np.c_[BUT, A, D, G, TEINTE, ECLAT, RETARD, NUAGE, VITESSE, FILS[FIL], LONG[FIL]].astype("<f4")
    DONNEES.mkdir(parents=True, exist_ok=True)
    t.tofile(DONNEES / "grains.bin")


def images():
    """Le P seul : fin de l'animation et arrêt (Plymouth), menu de l'ISO ; fond noir du menu installé."""
    p = masque_logo(720, 720, Z)                      # même taille que dans la vidéo
    im = Image.new("RGBA", (720, 720), (255, 255, 255, 0)); im.putalpha(Image.fromarray((p*255).astype("uint8")))
    im.save(PLYMOUTH / "logo.png", optimize=True)
    p = masque_logo(300, 300, .55); fond = Image.new("RGB", (800, 600), "black")
    fond.paste(Image.new("RGB", (300, 300), "white"), (250, 25), Image.fromarray((p*255).astype("uint8")))
    fond.save(RACINE / "artwork/splash.png", optimize=True)
    d = "M" + " L".join(f"{a:.2f} {b:.2f}" for a, b in (TRACE-[49, 51.5])*K*.55 + [400, 175])
    (RACINE / "artwork/splash.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600">'
        f'<rect width="800" height="600" fill="#000"/><path d="{d}" fill="none" stroke="#fff" '
        f'stroke-width="{8*K*.55:.2f}" stroke-linecap="round" stroke-linejoin="round"/></svg>\n')
    grub = SYSTEME / "usr/share/pontis/grub.png"; grub.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1024, 768), "black").save(grub, optimize=True)

if __name__ == "__main__":
    grains()
    images()
