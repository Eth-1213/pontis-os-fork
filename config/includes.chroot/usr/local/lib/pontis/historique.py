"""Les dernières notifications, pour la fenêtre de l'horloge. Gardées seulement tant que l'ordinateur est allumé. GPL-3.0."""
import json
import os
import time
from pathlib import Path

MAXIMUM = 4


def chemin():
    return Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "pontis-notifications.json"


def lire():
    try:
        liste = json.loads(chemin().read_text())
        return [n for n in liste if {"appli", "resume", "quand"} <= set(n)][:MAXIMUM]
    except (OSError, ValueError, TypeError):
        return []


def noter(appli, resume):
    liste = [dict(appli=appli, resume=resume, quand=time.time()), *lire()][:MAXIMUM]
    try:
        neuf = chemin().with_suffix(".neuf")
        neuf.write_text(json.dumps(liste))
        neuf.chmod(0o600)
        neuf.replace(chemin())
    except OSError:
        pass


def effacer():
    chemin().unlink(missing_ok=True)
