#!/usr/bin/python3
"""Teste le gestionnaire de fichiers Pontis. Lancer : xvfb-run -a python3 tests/test-fichiers.py"""
import importlib.machinery, importlib.util, os, sys, tempfile
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-fichiers"
spec = importlib.util.spec_from_loader("fichiers", importlib.machinery.SourceFileLoader("fichiers", str(chemin)))
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)

racine = Path(tempfile.mkdtemp())
(racine / "b.txt").write_text("b"); (racine / "É.txt").write_text("e"); (racine / "a").mkdir()
(racine / "a" / "x.txt").write_text("x"); (racine / ".cache").mkdir()

# Tri : dossiers d'abord, sans accent ni casse, cachés masqués
assert [l[0] for l in f.lister(racine, False)] == ["a", "b.txt", "É.txt"]
assert ".cache" in [l[0] for l in f.lister(racine, True)]
# Copie sans écrasement
c1 = f.copier(racine / "b.txt", racine, False); c2 = f.copier(racine / "b.txt", racine, False)
assert (c1.name, c2.name) == ("b (copie).txt", "b (copie 2).txt"), (c1, c2)
# Copie récursive, refus de copie dans soi-même, déplacement
f.copier(racine / "a", racine, False); assert (racine / "a (copie)" / "x.txt").exists()
try: f.copier(racine / "a", racine / "a", False); raise SystemExit("copie dans soi-même acceptée")
except OSError: pass
f.copier(racine / "É.txt", racine / "a", True); assert (racine / "a" / "É.txt").exists() and not (racine / "É.txt").exists()
assert f.taille_lisible(999) == "999 o" and f.taille_lisible(1500) == "1,5 Ko"

# Fenêtre réelle
from gi.repository import Gio
app = Gio.Application  # silence linter
fen = f.Fichiers(f.Gtk.Application(application_id="org.pontis.Test", flags=Gio.ApplicationFlags.NON_UNIQUE), racine)
noms = [l[f.NOM] for l in fen.store]; assert noms[0] == "a" and "b.txt" in noms, noms
fen.aller(racine / "a"); assert fen.dossier == (racine / "a").resolve()
fen.aller_historique(-1); assert fen.dossier == racine.resolve()
fen.aller_historique(1); fen.monter(); assert fen.dossier == racine.resolve()
fen.caches = True; fen.aller(racine, False); assert ".cache" in [l[f.NOM] for l in fen.store]
fen.alterner(); assert fen.pile.get_visible_child_name() == "liste"
fen.liste.get_selection().select_path(fen.chemin_de(str(racine / "b.txt")))
assert fen.selection() == [str(racine / "b.txt")]
fen.mettre_en_presse(False); assert f.Fichiers.presse == (False, [str(racine / "b.txt")])
fen.aller(racine / "a"); fen.coller(); assert (racine / "a" / "b.txt").exists()
print("Gestionnaire de fichiers : OK")
