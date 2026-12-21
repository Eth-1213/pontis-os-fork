#!/usr/bin/python3.12
"""Étape 1 (a besoin de PyGObject/cairo) : dessine chaque caractère non latin avec une vraie police
et enregistre un masque noir et blanc. L'étape 2 (squelettes.py) en tire des traits d'un seul tenant.
Usage : python3.12 rendre_masques.py DOSSIER_SORTIE"""
import sys
import gi
gi.require_version("Pango", "1.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo
import cairo

UNITES = {  # nom de fichier → (texte, police)
    "ja_0": ("こ", "WenQuanYi Zen Hei"), "ja_1": ("ん", "WenQuanYi Zen Hei"), "ja_2": ("に", "WenQuanYi Zen Hei"),
    "ja_3": ("ち", "WenQuanYi Zen Hei"), "ja_4": ("は", "WenQuanYi Zen Hei"),
    "zh_0": ("你", "WenQuanYi Zen Hei"), "zh_1": ("好", "WenQuanYi Zen Hei"),
    "ko_0": ("안", "WenQuanYi Zen Hei"), "ko_1": ("녕", "WenQuanYi Zen Hei"), "ko_2": ("하", "WenQuanYi Zen Hei"),
    "ko_3": ("세", "WenQuanYi Zen Hei"), "ko_4": ("요", "WenQuanYi Zen Hei"),
    "ar_0": ("مرحبا", "DejaVu Sans"),
}
TAILLE = 360
dossier = sys.argv[1]
for nom, (texte, police) in UNITES.items():
    s = cairo.ImageSurface(cairo.FORMAT_A8, TAILLE * 3, TAILLE * 2)
    cr = cairo.Context(s)
    lay = PangoCairo.create_layout(cr)
    lay.set_font_description(Pango.FontDescription(f"{police} {TAILLE}px"))
    lay.set_text(texte, -1)
    cr.move_to(TAILLE * 0.2, TAILLE * 0.2); cr.set_source_rgba(0, 0, 0, 1); PangoCairo.show_layout(cr, lay)
    s.flush(); s.write_to_png(f"{dossier}/{nom}.png")
print("masques écrits :", len(UNITES))
