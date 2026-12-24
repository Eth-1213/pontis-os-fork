#!/usr/bin/env python3
"""Les images du choix « Pontis OS ou Windows » que dessine Pontis Boot quand Windows est à côté.

choix.bin : deux écrans de 400 x 510 (Pontis choisi, puis Windows choisi), puis les lignes
« Pontis OS starts in N seconds » de 8 à 1 (400 x 30), en pixels BGRA sur fond noir. GPL-3.0."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[2] / "config/includes.chroot/usr"
LARGEUR, HAUTEUR, LIGNE = 400, 510, 30
INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"


def ecran(choisi):
    f = 3
    im = Image.new("RGB", (LARGEUR * f, HAUTEUR * f))
    logo = Image.open(RACINE / "share/plymouth/themes/pontis/logo.png").convert("RGBA")
    logo = logo.crop(logo.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox())
    logo = logo.resize((146 * f, 181 * f), Image.LANCZOS)
    im.paste(logo, ((LARGEUR - 146) // 2 * f, 10 * f), logo)
    d = ImageDraw.Draw(im)
    for i, nom in enumerate(("Pontis OS", "Windows")):
        y = 290 + i * 76
        fond, encre = ((46, 196, 182), (0, 0, 0)) if i == choisi else ((29, 29, 30), (255, 255, 255))
        d.rounded_rectangle((60 * f, y * f, 340 * f, (y + 60) * f), 30 * f, fill=fond)
        d.text((200 * f, (y + 30) * f), nom, font=ImageFont.truetype(INTER.format("Bold"), 21 * f), fill=encre,
               anchor="mm")
    return im.resize((LARGEUR, HAUTEUR), Image.LANCZOS)


def ligne(secondes):
    im = Image.new("RGB", (LARGEUR, LIGNE))
    unite = "second" if secondes == 1 else "seconds"
    ImageDraw.Draw(im).text((200, 15), f"Pontis OS starts in {secondes} {unite}",
                            font=ImageFont.truetype(INTER.format("Regular"), 15), fill=(136, 136, 136), anchor="mm")
    return im


def main():
    images = [ecran(0), ecran(1)] + [ligne(n) for n in range(8, 0, -1)]
    (RACINE / "local/share/pontis/demarrage/choix.bin").write_bytes(
        b"".join(i.convert("RGBX").tobytes("raw", "BGRX") for i in images))


if __name__ == "__main__":
    main()
