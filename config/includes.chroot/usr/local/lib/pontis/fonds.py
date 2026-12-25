"""Fond d'écran : la version de nuit d'un fond, quand on la demande (ou que le thème est sombre) et qu'elle existe."""
import os
from pathlib import Path


CONNEXION = "/var/lib/pontis/connexion.conf"      # lu par la page de connexion, à travers theme.conf.user
LIVRES = Path(__file__).resolve().parents[3] / "share/wallpapers/Pontis"


def pour_connexion(chemin):
    """Le nom que la page de connexion connaît ; None pour une photo personnelle, qu'elle ne peut pas lire."""
    fond = Path(chemin)
    if fond == LIVRES / "pont.png":
        return "londres"
    if fond.parent == LIVRES / "ponts":
        return fond.stem.lower().replace(" ", "-")
    return None


def _config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pontis"


def mode():
    """Le choix fait dans Paramètres : « clair », « sombre », ou « auto » (comme le thème)."""
    try:
        choix = (_config() / "fond-mode").read_text().strip()
    except OSError:
        return "auto"
    return choix if choix in ("clair", "sombre") else "auto"


def de_nuit(sombre=None):
    """Le choix du fond passe avant le thème ; sans choix, « sombre » (ou le thème) décide."""
    if mode() != "auto":
        return mode() == "sombre"
    return not (_config() / "light").exists() if sombre is None else sombre


def noter_connexion():
    """Recopie le pont et le thème choisis là où la page de connexion peut les lire."""
    config = _config()
    try:
        choix = (config / "fond").read_text().strip()
    except OSError:
        choix = ""
    nom = pour_connexion(choix if choix and os.path.isfile(choix) else LIVRES / "pont.png")
    cible = os.environ.get("PONTIS_CONNEXION", CONNEXION)
    if nom and os.path.isfile(cible):
        try:
            with open(cible, "w") as f:
                f.write(f"[General]\npont={nom}\nnuit={'true' if de_nuit() else 'false'}\n")
        except OSError:
            pass


def du_theme(chemin, sombre=None):
    """Pour « dossier/nom.ext », la nuit est « dossier/nuit/nom.jpg »."""
    sombre = de_nuit(sombre)
    fond = Path(chemin)
    nuit = fond.parent / "nuit" / (fond.stem + ".jpg")
    return str(nuit) if sombre and nuit.is_file() else str(chemin)
