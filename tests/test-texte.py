#!/usr/bin/python3
"""Teste l'éditeur de texte Pontis. Lancer : xvfb-run -a python3 tests/test-texte.py"""
import importlib.machinery, importlib.util, os, stat, tempfile
from pathlib import Path

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-texte"
spec = importlib.util.spec_from_loader("t", importlib.machinery.SourceFileLoader("t", str(chemin)))
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)

d = Path(tempfile.mkdtemp())
# Lecture : UTF-8 (avec ou sans BOM), Latin-1 de secours, binaire refusé
(d / "a.txt").write_bytes("été\n".encode()); assert t.lire_texte(d / "a.txt") == ("été\n", "utf-8")
(d / "b.txt").write_bytes(b"\xef\xbb\xbfbonjour"); assert t.lire_texte(d / "b.txt") == ("bonjour", "utf-8")
(d / "c.txt").write_bytes("été".encode("latin-1")); assert t.lire_texte(d / "c.txt") == ("été", "latin-1")
(d / "d.bin").write_bytes(b"\x00\x01\x02")
try: t.lire_texte(d / "d.bin"); raise SystemExit("binaire accepté")
except ValueError: pass
# Écriture atomique : droits conservés, aucun fichier temporaire laissé, encodage d'origine respecté
x = d / "script.sh"; x.write_text("old"); x.chmod(0o755)
t.ecrire_texte(x, "nouveau"); assert x.read_text() == "nouveau" and stat.S_IMODE(x.stat().st_mode) == 0o755
t.ecrire_texte(d / "c.txt", "été", "latin-1"); assert (d / "c.txt").read_bytes() == "été".encode("latin-1")
assert sorted(p.name for p in d.iterdir() if p.name.startswith(".")) == []
try: t.ecrire_texte(d / "absent" / "f.txt", "x"); raise SystemExit("dossier absent accepté")
except OSError: pass

# Fenêtre réelle
Gtk, Gio, Texte = t.interface()
app = Gtk.Application(application_id="org.pontis.TestTexte", flags=Gio.ApplicationFlags.NON_UNIQUE)
(d / "prog.py").write_text("print('salut')\nprint('salut')\n")
fen = Texte(app, str(d / "prog.py"))
assert fen.contenu().startswith("print") and not fen.tampon.get_modified()
assert fen.tampon.get_language().get_name() == "Python", fen.tampon.get_language()
fen.tampon.insert_at_cursor("# "); assert fen.tampon.get_modified() and fen.get_title().startswith("•")
assert fen.enregistrer() and (d / "prog.py").read_text().startswith("# print") and not fen.tampon.get_modified()
fen.recherche.set_text("salut"); fen.remplacement.set_text("coucou"); fen.remplacer(True)
assert fen.contenu().count("coucou") == 2
fen.tampon.undo(); assert fen.contenu().count("coucou") < 2
print("Éditeur de texte : OK")
