#!/usr/bin/env python3
"""La carte de gauche de l'installateur (dessin 5B1) : le pont dans un cadre blanc épais, les tours
passant par-dessus. Reprend le découpage de la page de connexion. GPL-3.0."""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RACINE = Path(__file__).resolve().parents[2] / "config/includes.chroot/usr/share"
THEME, SORTIE = RACINE / "sddm/themes/pontis", RACINE / "pontis/installation"
TAILLE = (620, 800)                        # la moitié gauche d'un écran 1280x800
CADRE, DEDANS = (36, 200, 564, 764), (58, 222, 542, 742)
PHOTO = (-475, -85)                        # où poser la photo : la tour de gauche au milieu du cadre


def arrondi(boite, rayon, f=4):
    m = Image.new("L", (TAILLE[0] * f, TAILLE[1] * f), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * f for v in boite], rayon * f, fill=255)
    return m.resize(TAILLE, Image.LANCZOS)


def teinte(masque, couleur, force=1.0):
    im = Image.new("RGBA", TAILLE, couleur + (0,))
    im.putalpha(masque.point(lambda a: int(a * force)))
    return im


def decalee(masque, dy, flou):
    m = Image.new("L", TAILLE, 0)
    m.paste(masque, (0, dy))
    return m.filter(ImageFilter.GaussianBlur(flou))


def main():
    photo = Image.open(THEME / "fond.png").convert("RGBA")
    decoupe = Image.open(THEME / "devant.png").convert("RGBA").getchannel("A")
    alpha = Image.new("L", photo.size, 0)
    alpha.paste(decoupe, (0, 0))
    tours = photo.copy()
    tours.putalpha(alpha)
    plein, tour = Image.new("RGBA", TAILLE, (0, 0, 0, 0)), Image.new("RGBA", TAILLE, (0, 0, 0, 0))
    plein.paste(photo, PHOTO)
    tour.paste(tours, PHOTO)

    carte = Image.new("RGBA", TAILLE, (0, 0, 0, 0))
    cadre = arrondi(CADRE, 44)
    carte.alpha_composite(teinte(decalee(cadre, 24, 30), (0, 0, 0), .25))
    carte.alpha_composite(teinte(decalee(cadre, 2, 5), (0, 0, 0), .12))
    carte.alpha_composite(teinte(cadre, (255, 255, 255)))
    dedans = arrondi(DEDANS, 31)
    x1, y1, x2, y2 = DEDANS
    carte.paste(plein, (0, 0), dedans)
    bas = Image.new("L", TAILLE, 0)                      # le bas s'assombrit : le P blanc se lit
    for y in range(y1, y2):
        u = (y - y1) / (y2 - y1)
        ImageDraw.Draw(bas).line((x1, y, x2, y), fill=int(max(0, u - .4) / .6 * 118))
    carte.alpha_composite(teinte(ImageChops.multiply(bas, dedans), (0, 0, 0)))

    haut = Image.new("L", TAILLE, 0)                     # seules les tours sortent du cadre
    ImageDraw.Draw(haut).rectangle((CADRE[0], 0, CADRE[2] - 1, CADRE[1] + 150), fill=255)
    sommet = ImageChops.multiply(tour.getchannel("A"), haut)
    ombre = decalee(sommet, 6, 5)
    clip = Image.new("L", TAILLE, 0)
    ImageDraw.Draw(clip).rectangle((CADRE[0], 0, CADRE[2] - 1, DEDANS[1]), fill=255)
    carte.alpha_composite(teinte(ImageChops.multiply(ombre, clip), (0, 0, 0), .45))
    tour.putalpha(sommet)
    carte.alpha_composite(tour)
    SORTIE.mkdir(parents=True, exist_ok=True)
    carte.save(SORTIE / "carte.png", optimize=True)


if __name__ == "__main__":
    main()
