#!/usr/bin/python3
"""Teste pontis-luminosite et pontis-energie. Lancer : python3 tests/test-energie.py"""
import importlib.machinery, importlib.util, io, os, sys, tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

racine = Path(__file__).resolve().parent.parent
bin_ = racine / "config/includes.chroot/usr/local/bin"
def charger(nom):
    spec = importlib.util.spec_from_loader(nom, importlib.machinery.SourceFileLoader(nom, str(bin_ / nom)))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
lum, ene = charger("pontis-luminosite"), charger("pontis-energie")
systeme = lum.systeme

# ---- Luminosité : touches +5 / -5, valeur absolue, bornes, messages
journal = Path(tempfile.mkdtemp()) / "j"; fake = Path(tempfile.mkdtemp())
for nom, corps in (("busctl", f'echo "busctl $*" >> {journal}'), ("notify-send", f'echo "notify $*" >> {journal}')):
    (fake / nom).write_text("#!/bin/sh\n" + corps + "\n"); (fake / nom).chmod(0o755)
os.environ["PATH"] = f"{fake}:/usr/bin:/bin"
sysfs = Path(tempfile.mkdtemp()) / "backlight/panel"; sysfs.mkdir(parents=True)
(sysfs / "brightness").write_text("500"); (sysfs / "max_brightness").write_text("1000")
lire0, definir0 = systeme.luminosite_lire, systeme.luminosite_definir
systeme.luminosite_lire = lambda racine=None: lire0(racine or sysfs.parent); systeme.luminosite_definir = lambda p, racine=None: definir0(p, racine or sysfs.parent)
def lancer(*args):
    sortie, erreur = io.StringIO(), io.StringIO()
    with redirect_stdout(sortie), redirect_stderr(erreur): code = lum.principal(list(args))
    return code, sortie.getvalue().strip(), erreur.getvalue().strip()
def appels(): return journal.read_text() if journal.exists() else ""

assert lancer("info") == (0, "50", "")
assert lancer("+10")[0] == 0 and "SetBrightness ssu backlight panel 600" in appels() and "synchronous:luminosite" in appels() and "60 %" in appels()
journal.unlink(); assert lancer("-10")[0] == 0 and "panel 400" in appels()
journal.unlink(); assert lancer("80")[0] == 0 and "panel 800" in appels()
journal.unlink(); assert lancer("-100")[0] == 0 and "panel 50" in appels()                  # plancher à 5 %
journal.unlink(); assert lancer("+999")[0] == 0 and "panel 1000" in appels()
for mauvais in ([], ["abc"], ["50; reboot"], ["+5", "x"], ["--help"], ["+99999"]):
    journal.unlink(missing_ok=True); code, _, _ = lancer(*mauvais); assert code == 2 and "busctl" not in appels(), mauvais
systeme.luminosite_lire = lambda racine=None: None
code, _, erreur = lancer("+5"); assert code == 1 and "pas de réglage" in erreur and lancer("info") == (1, "aucun", "")

# ---- Énergie : une alerte par seuil, urgence correcte, remise à zéro après recharge
recues, courante = [], [None]
systeme.batterie_lire = lambda: courante[0]
notifier = lambda titre, texte, urgence: recues.append((titre, texte, urgence))
B = lambda p, e="decharge": dict(pourcent=p, etat=e, secteur=False)
etat = None
for batterie, attendu in ((B(40), 0), (B(15), 1), (B(14), 0), (B(9), 0), (B(5), 1), (B(4), 0), (B(80, "charge"), 0), (B(14), 1), (None, 0)):
    courante[0] = batterie; avant = len(recues); etat = ene.verifier(etat, notifier); assert len(recues) - avant == attendu, (batterie, recues)
assert recues[0] == ("Batterie faible", "Il reste 15 %. Pensez à brancher le chargeur.", "normal")
assert recues[1] == ("Batterie presque vide", "Il reste 5 %. Branchez le chargeur maintenant.", "critical") and recues[2][2] == "normal"
print("Énergie : OK")
