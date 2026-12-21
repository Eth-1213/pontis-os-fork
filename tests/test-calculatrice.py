#!/usr/bin/python3
"""Teste la calculatrice Pontis. Lancer : xvfb-run -a python3 tests/test-calculatrice.py"""
import importlib.machinery, importlib.util, math
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-calculatrice"
spec = importlib.util.spec_from_loader("c", importlib.machinery.SourceFileLoader("c", str(chemin)))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)

def f(texte): return c.formater(c.calculer(texte))
assert f("2+3×4") == "14" and f("(2+3)×4") == "20" and f("10÷4") == "2,5" and f("7−10") == "-3"
assert f("0,1+0,2") == "0,3"                     # pas de 0,30000000000000004
assert f("2^10") == "1024" and f("2²") == "4" and f("10%3") == "1" and f("-2^2") == "-4"
assert f("sqrt(16)") == "4" and f("√(81)") == "9" and f("abs(-5)") == "5"
assert f("pi").startswith("3,14159") and f("log(1000)") == "3" and f("cos(0)") == "1"
assert f("1/3") == "0,333333333333"
assert f("+".join(["1"] * 90)) == "90"      # une longue addition reste permise
assert f("((((((1))))))") == "1"
for mauvais, message in (("1/0", "zéro"), ("1%0", "zéro"), ("sqrt(-1)", "domaine"), ("2^100000", "grand"), ("9^9^9", "grand"),
                         ("2+", "invalide"), ("abc", "invalide"), ("__import__('os')", "invalide"), ("().__class__", "invalide"),
                         ("open('x')", "invalide"), ("1;2", "invalide"), ("a=1", "invalide"), ("1" * 300, "longue"),
                         ("-" * 150 + "1", "complexe")):
    try: c.calculer(mauvais); raise SystemExit(f"accepté : {mauvais!r}")
    except c.ErreurCalcul as e: assert message in str(e), (mauvais, str(e))

Gtk, Gio, Calculatrice = c.interface()
app = Gtk.Application(application_id="org.pontis.TestCalc", flags=Gio.ApplicationFlags.NON_UNIQUE)
fen = Calculatrice(app)
for t in "12+30": fen.appuyer(t)
assert fen.historique.get_text() == "= 42", fen.historique.get_text()
fen.appuyer("="); assert fen.champ.get_text() == "42" and fen.historique.get_text() == "12+30 ="
fen.appuyer("⌫"); assert fen.champ.get_text() == "4"
fen.appuyer("C"); assert fen.champ.get_text() == ""
for t in "1÷0": fen.appuyer(t)
fen.appuyer("="); assert "zéro" in fen.historique.get_text()
print("Calculatrice : OK")
