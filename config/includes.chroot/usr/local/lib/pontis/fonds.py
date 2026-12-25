"""Fond d'écran : la version de nuit d'un fond, quand le thème est sombre et qu'elle existe."""
import os
from pathlib import Path


def du_theme(chemin, sombre=None):
    """Pour « dossier/nom.ext », la nuit est « dossier/nuit/nom.jpg »."""
    if sombre is None:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "pontis"
        sombre = not (config / "light").exists()
    fond = Path(chemin)
    nuit = fond.parent / "nuit" / (fond.stem + ".jpg")
    return str(nuit) if sombre and nuit.is_file() else str(chemin)
