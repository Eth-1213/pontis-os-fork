#!/usr/bin/python3
"""Teste le terminal Pontis. Lancer : xvfb-run -a python3 tests/test-terminal.py"""
import importlib.machinery, importlib.util, sys
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-terminal"
spec = importlib.util.spec_from_loader("terminal", importlib.machinery.SourceFileLoader("terminal", str(chemin)))
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
from gi.repository import Gio, GLib, Gtk

def lire(vte):
    return vte.get_text_format(t.Vte.Format.TEXT) or ""

app = Gtk.Application(application_id="org.pontis.TestTerminal", flags=Gio.ApplicationFlags.NON_UNIQUE)
resultat = []

def verifier(fen):
    vte = fen.actif()
    texte = lire(vte)
    assert "PONTIS_OK" in texte, texte
    assert not fen.onglets.get_show_tabs()
    fen.nouvel_onglet("/tmp", ["sh", "-c", "echo SECOND; sleep 5"])
    assert fen.onglets.get_n_pages() == 2 and fen.onglets.get_show_tabs()
    fen.zoom(2); assert fen.taille == 14
    fen.zoom(0); assert fen.taille == 12
    GLib.timeout_add(700, lambda: (resultat.append("SECOND" in lire(fen.actif())), app.quit(), False)[2])
    return False

def lancer(a):
    fen = t.Terminal(a, str(Path.home()), ["sh", "-c", "echo PONTIS_OK; sleep 5"])
    GLib.timeout_add(1000, verifier, fen)

app.connect("activate", lancer); app.run([])
assert resultat == [True], resultat
print("Terminal : OK")
