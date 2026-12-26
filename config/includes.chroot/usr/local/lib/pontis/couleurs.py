"""Couleurs et icônes de Pontis : une seule liste pour les Paramètres, le bureau et l'assistant."""
import colorsys

# (dossier d'icônes, français, anglais, couleur). Mêmes couleurs que tools/icones/generer.js.
COULEURS = [("turquoise", "Turquoise", "Turquoise", "#2ec4b6"), ("bleu", "Bleu", "Blue", "#0870f9"),
            ("violet", "Violet", "Purple", "#822ee1"), ("rose", "Rose", "Pink", "#ed228e"),
            ("rouge", "Rouge", "Red", "#ec1927"), ("orange", "Orange", "Orange", "#f16806"),
            ("jaune", "Jaune", "Yellow", "#e7ab06"), ("vert", "Vert", "Green", "#2dc05e"),
            ("graphite", "Graphite", "Graphite", "#7a7d84")]
DEFAUT = COULEURS[0][3]
ICONES = ("auto", "clair", "sombre")


def _rvb(couleur):
    return [int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def famille(couleur):
    """Dossier d'icônes le plus proche d'une couleur, même ancienne ou personnelle."""
    couleur = couleur.lower()
    for nom, _fr, _en, valeur in COULEURS:
        if valeur == couleur:
            return nom
    t, _v, s = colorsys.rgb_to_hls(*_rvb(couleur))
    if s < .15:
        return "graphite"

    def ecart(c):
        d = abs(colorsys.rgb_to_hls(*_rvb(c[3]))[0] - t)
        return min(d, 1 - d)
    return min(COULEURS[:-1], key=ecart)[0]


def encre(couleur):
    """Texte noir ou blanc, le plus lisible sur cette couleur."""
    r, v, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in _rvb(couleur)]
    return "#000000" if .2126 * r + .7152 * v + .0722 * b > .3 else "#ffffff"


def variante(mode, clair, couleur):
    """Dossier des icônes à utiliser : en automatique, plaques foncées en thème sombre, blanches en thème clair."""
    sombre = mode == "sombre" or (mode != "clair" and not clair)
    return ("sombre-" if sombre else "clair-") + famille(couleur)
