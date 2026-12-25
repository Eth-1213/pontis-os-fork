"""Fond d'écran : la version de nuit d'un fond, quand le thème est sombre et qu'elle existe."""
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


def noter_connexion():
    """Recopie le pont et le thème choisis là où la page de connexion peut les lire."""
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pontis"
    try:
        choix = (config / "fond").read_text().strip()
    except OSError:
        choix = ""
    nom = pour_connexion(choix if choix and os.path.isfile(choix) else LIVRES / "pont.png")
    cible = os.environ.get("PONTIS_CONNEXION", CONNEXION)
    if nom and os.path.isfile(cible):
        try:
            with open(cible, "w") as f:
                f.write(f"[General]\npont={nom}\nnuit={'false' if (config / 'light').exists() else 'true'}\n")
        except OSError:
            pass


def du_theme(chemin, sombre=None):
    """Pour « dossier/nom.ext », la nuit est « dossier/nuit/nom.jpg »."""
    if sombre is None:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pontis"
        sombre = not (config / "light").exists()
    fond = Path(chemin)
    nuit = fond.parent / "nuit" / (fond.stem + ".jpg")
    return str(nuit) if sombre and nuit.is_file() else str(chemin)
