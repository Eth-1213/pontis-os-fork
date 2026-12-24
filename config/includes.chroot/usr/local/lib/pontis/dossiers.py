"""Les dossiers des Favoris (Téléchargements, Bureau, Documents) : toujours là, et protégés."""
import os
from pathlib import Path

from gi.repository import GLib

FAVORIS = (("download", GLib.UserDirectory.DIRECTORY_DOWNLOAD, "Downloads"),
           ("desktop", GLib.UserDirectory.DIRECTORY_DESKTOP, "Desktop"),
           ("documents", GLib.UserDirectory.DIRECTORY_DOCUMENTS, "Documents"))


def favoris():
    """(clé, chemin) des trois dossiers, avec le nom choisi par la session s'il y en a un."""
    for cle, special, defaut in FAVORIS:
        chemin = GLib.get_user_special_dir(special)
        yield cle, Path(chemin) if chemin and Path(chemin) != Path.home() else Path.home() / defaut


def creer():
    for _cle, chemin in favoris():
        try:
            chemin.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass


def protege(chemin):
    """Vrai pour un de ces dossiers ou le dossier personnel : ni jeté, ni renommé, ni déplacé."""
    cible = os.path.abspath(str(chemin))
    return cible == str(Path.home()) or any(cible == os.path.abspath(str(c)) for _cle, c in favoris())
