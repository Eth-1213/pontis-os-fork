#!/usr/bin/env python3
"""Génère config/includes.chroot/usr/local/lib/pontis/glyphes_manuscrit.py

Jeu de tracés « manuscrit Pontis » : chaque lettre est une liste de traits (suites de points),
dans l'ordre où la main les écrit, pour que l'assistant de bienvenue puisse *écrire* le mot
au lieu de l'afficher.

 • a–z : cursive monotrait « Hershey Script Simplex » (domaine public, via le paquet pip
   `Hershey-Fonts`, licence MIT) — c'est la seule donnée reprise ;
 • accents : dessinés à la main ici. (Pas d'alphabets non latins : mes essais de hiragana et de
   cyrillique tracés à la main n'étaient pas assez beaux.)

Repère : y vers le haut, ligne de base = 0, hauteur de x = 1.0.
Usage : pip install Hershey-Fonts && python3 artwork/ecriture/generer.py
"""
from pathlib import Path
from HersheyFonts import HersheyFonts

SORTIE = Path(__file__).resolve().parents[2] / "config/includes.chroot/usr/local/lib/pontis/glyphes_manuscrit.py"

h = HersheyFonts(); h.load_default_font("scripts")
GLYPHES = {}
for c in "abcdefghijklmnopqrstuvwxyz":
    g = list(h.glyphs_for_text(c))[0]
    traits = [[((x - g.left_offset) / 9, (9 - y) / 9) for x, y in s] for s in g.strokes]
    GLYPHES[c] = (g.char_width / 9, traits)
GLYPHES[" "] = (0.9, [])
GLYPHES["-"] = (0.8, [[(0.1, 0.45), (0.7, 0.5)]])

# --- accents (posés au-dessus de la lettre de base) ---
def accent(nom, cx):
    return {
        "aigu": [[(cx - 0.12, 1.38), (cx + 0.18, 1.78)]],
        "grave": [[(cx + 0.12, 1.38), (cx - 0.18, 1.78)]],
        "circ": [[(cx - 0.22, 1.4), (cx, 1.72), (cx + 0.22, 1.4)]],
        "trema": [[(cx - 0.2, 1.55), (cx - 0.19, 1.55)], [(cx + 0.2, 1.55), (cx + 0.21, 1.55)]],
    }[nom]
for car, (base, nom) in {"é": ("e", "aigu"), "è": ("e", "grave"), "ê": ("e", "circ"), "ë": ("e", "trema"),
                         "à": ("a", "grave"), "â": ("a", "circ"), "á": ("a", "aigu"), "ô": ("o", "circ"),
                         "ó": ("o", "aigu"), "î": ("i", "circ"), "ï": ("i", "trema"), "ù": ("u", "grave"),
                         "û": ("u", "circ"), "ü": ("u", "trema"), "ö": ("o", "trema"), "ä": ("a", "trema"),
                         "í": ("i", "aigu"), "ú": ("u", "aigu")}.items():
    adv, tr = GLYPHES[base]
    GLYPHES[car] = (adv, tr + accent(nom, 0.55))

def arrondi(t):
    return [[(round(x, 3), round(y, 3)) for x, y in s] for s in t]
lignes = ['"""Généré par artwork/ecriture/generer.py — ne pas modifier à la main."""', "GLYPHES = {"]
for k, (adv, tr) in GLYPHES.items():
    lignes.append(f"    {k!r}: ({round(adv, 3)}, {arrondi(tr)!r}),")
lignes.append("}")
SORTIE.write_text("\n".join(lignes) + "\n")
print("écrit", SORTIE, len(GLYPHES), "glyphes")
