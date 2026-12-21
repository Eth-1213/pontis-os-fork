#!/usr/bin/python3
"""Teste la capture d'écran Pontis avec de faux grim, slurp et wl-copy. Lancer : python3 tests/test-capture.py"""
import importlib.machinery, importlib.util, os, subprocess, sys, tempfile
from datetime import datetime
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-capture"
spec = importlib.util.spec_from_loader("c", importlib.machinery.SourceFileLoader("c", str(chemin)))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)

bin_, journal, copie = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()) / "journal", Path(tempfile.mkdtemp()) / "presse-papiers"
def faux(nom, corps):
    p = bin_ / nom; p.write_text("#!/bin/sh\necho \"%s $*\" >> '%s'\n%s\n" % (nom, journal, corps)); p.chmod(0o755)
def appels(): return journal.read_text() if journal.exists() else ""
def vider(): journal.unlink(missing_ok=True)
os.environ["PATH"] = f"{bin_}:/usr/bin:/bin"
faux("grim", 'for dernier; do :; done; printf "\\211PNG-fake" > "$dernier"')
faux("slurp", 'echo "${SLURP:-10,20 300x200}"; exit ${SLURP_CODE:-0}')
faux("wl-copy", f"cat > '{copie}'")
faux("notify-send", "exit 0")

# Fonctions pures
assert c.analyser_arguments([]) == ("ecran", False, 0) and c.analyser_arguments(["zone", "--copier", "--delai", "5"]) == ("zone", True, 5)
assert c.analyser_arguments(["--delai", "999"])[2] == 30
for mauvais in (["--rm"], ["zone", "--delai"], ["--delai", "abc"]):
    try: c.analyser_arguments(mauvais); raise SystemExit(f"accepté : {mauvais}")
    except c.ErreurCapture: pass
assert c.geometrie_valide("10,20 300x200\n") == "10,20 300x200" and c.geometrie_valide("-5,0 1x1") == "-5,0 1x1"
for mauvais in ("", "10,20 0x200", "10,20 300x0", "10,20 300x200; reboot", "-o x", "10,20 300x200 extra", "1e9,0 5x5"):
    try: c.geometrie_valide(mauvais); raise SystemExit(f"géométrie acceptée : {mauvais!r}")
    except c.ErreurCapture: pass
d = Path(tempfile.mkdtemp()); t = datetime(2026, 12, 21, 17, 30, 5)
assert c.nom_fichier(d, t).name == "Capture 2026-12-21 17-30-05.png"
(d / "Capture 2026-12-21 17-30-05.png").write_text("x"); assert c.nom_fichier(d, t).name == "Capture 2026-12-21 17-30-05 (2).png"

# Plein écran : fichier créé dans le dossier, copié dans le presse-papiers, pas de slurp
vider(); f = c.capturer("ecran", dossier=d / "Captures")
assert f.parent == d / "Captures" and f.read_bytes().startswith(b"\x89PNG") and copie.read_bytes() == f.read_bytes() and "slurp" not in appels()
# Deux captures dans la même seconde : aucune n'écrase l'autre
c.nom_fichier = lambda dossier, maintenant=None, vrai=c.nom_fichier: vrai(dossier, t)
a, b = c.capturer("ecran", dossier=d / "Captures2"), c.capturer("ecran", dossier=d / "Captures2"); assert a != b and a.exists() and b.exists()
# Zone : la géométrie choisie passe à grim
vider(); f = c.capturer("zone", dossier=d / "Zones"); assert "grim -g 10,20 300x200 " in appels()
# Annulation (Échap) : aucune erreur, aucun fichier
os.environ["SLURP_CODE"] = "1"; assert c.capturer("zone", dossier=d / "Annule") is None and not (d / "Annule").exists()
# Sortie de slurp piégée : refusée avant d'atteindre grim
os.environ["SLURP_CODE"] = "0"; os.environ["SLURP"] = "0,0 5x5; touch /tmp/pwned"; vider()
try: c.capturer("zone", dossier=d / "Piege"); raise SystemExit("géométrie piégée acceptée")
except c.ErreurCapture: pass
assert "grim" not in appels(); del os.environ["SLURP"]
# Copie seule : aucun fichier laissé
avant = set(Path(tempfile.gettempdir()).glob("pontis-capture-*")); assert c.capturer("ecran", copier=True) is None
assert set(Path(tempfile.gettempdir()).glob("pontis-capture-*")) == avant and copie.read_bytes().startswith(b"\x89PNG")
# grim en échec : erreur claire, pas de fichier vide
faux("grim", 'echo "compositor doesn\'t support screencopy" >&2; exit 1')
try: c.capturer("ecran", dossier=d / "Echec"); raise SystemExit("échec de grim ignoré")
except c.ErreurCapture as e: assert "screencopy" in str(e)
assert not list((d / "Echec").glob("*"))
# Outil absent
os.environ["PATH"] = "/nonexistent"
try: c.capturer("ecran", dossier=d / "Rien"); raise SystemExit("outil absent ignoré")
except c.ErreurCapture as e: assert "grim" in str(e)

# Ligne de commande de bout en bout
os.environ["PATH"] = f"{bin_}:/usr/bin:/bin"; faux("grim", 'for dernier; do :; done; printf "\\211PNG-fake" > "$dernier"'); vider()
home = Path(tempfile.mkdtemp())
r = subprocess.run([sys.executable, str(chemin), "ecran"], env={**os.environ, "HOME": str(home), "XDG_PICTURES_DIR": str(home / "Pictures")}, capture_output=True, text=True)
assert r.returncode == 0 and list((home / "Pictures/Captures").glob("Capture *.png")) and "notify-send" in appels() and "Capture enregistrée" in appels(), (r.stderr, appels())
r = subprocess.run([sys.executable, str(chemin), "--bizarre"], env=os.environ, capture_output=True, text=True); assert r.returncode == 1
print("Capture : OK")
