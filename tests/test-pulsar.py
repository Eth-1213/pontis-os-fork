#!/usr/bin/python3
"""Contrôles QuickSearch. Lancer dans une session labwc de test."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

binary = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/local/bin"
qs = runpy.run_path(str(binary / "pontis-quicksearch"), run_name="quicksearch")
Gtk = qs["Gtk"]
calcul = qs["calcul"]
assert calcul("2*(3,5+1)") == "9"
assert calcul("12 km en m") == "12000 m"
assert calcul("20 °C en °F") == "68 °F"
assert calcul("1/0") is None
assert calcul("__import__('os')") is None
assert qs["proche"]("firfeox", "firefox")


def events():
    while Gtk.events_pending():
        Gtk.main_iteration_do(False)


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "Documents").mkdir()
    (root / "Documents/Été.txt").touch()
    (root / ".secret").touch()
    (root / "lien").symlink_to(root)
    docs = list(qs["fichiers"](root))
    assert [e.nom for e in docs] == ["Documents", "Été.txt"]
    assert docs[1].score("ete") == 1
    assert len(list(qs["fichiers"](root, 1))) == 1

    class Test(qs["Recherche"]):
        def indexer(self):
            pass

    window = Test("")
    window.charger(docs)
    events()
    assert window.colonnes == 1
    assert window.apps
    window.champ.set_text("ete")
    window.galerie("files")
    assert window.colonnes == 4 and window.resultats == [docs[1]]
    window.champ.set_text("")
    window.revenir()
    assert window.champ.get_text() == "ete" and window.colonnes == 1
    window.champ.set_text("")
    window.galerie("apps")
    assert all(e.app for e in window.resultats) and window.colonnes == 4
    assert window.boutons
    window.hide()
    events()
print("QuickSearch OK")
