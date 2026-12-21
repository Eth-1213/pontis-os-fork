#!/usr/bin/python3
"""Teste les Archives Pontis, y compris les archives piégées. Lancer : xvfb-run -a python3 tests/test-archives.py"""
import importlib.machinery, importlib.util, io, os, subprocess, tarfile, tempfile, zipfile
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-archives"
spec = importlib.util.spec_from_loader("a", importlib.machinery.SourceFileLoader("a", str(chemin)))
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

assert [a.format_de(n) for n in ("x.ZIP", "x.tar.gz", "x.tgz", "x.7z", "x.rar", "x.txt")] == ["zip", "tar", "tar", "7z", "7z", None]
assert a.nom_sans_extension("photos.tar.gz") == "photos" and a.nom_sans_extension("a.b.zip") == "a.b" and a.nom_sans_extension(".zip") == ".zip"

d = Path(tempfile.mkdtemp())
src = d / "src"; (src / "sous").mkdir(parents=True); (src / "a.txt").write_text("alpha"); (src / "sous" / "b.txt").write_text("beta")

# Création ZIP puis relecture, sans écraser
z = a.creer_zip([src], d / "src.zip"); assert z.name == "src.zip"
assert a.creer_zip([src], d / "src.zip").name == "src (2).zip"
noms = {n for n, *_ in a.lister(z)}; assert {"src/a.txt", "src/sous/b.txt"} <= noms, noms
dest = a.extraire(z, d / "sortie"); assert (dest / "src/sous/b.txt").read_text() == "beta"

# TAR.GZ
t = d / "src.tar.gz"
with tarfile.open(t, "w:gz") as tf: tf.add(src, "src")
assert (a.extraire(t, d / "sortie_tar") / "src/a.txt").read_text() == "alpha"

# 7z (si installé)
if any(__import__("shutil").which(n) for n in ("7z", "7zz", "7za")):
    sept = d / "src.7z"; subprocess.run([a.sept_z(), "a", str(sept), str(src)], capture_output=True, check=True)
    assert (a.extraire(sept, d / "sortie_7z") / "src/a.txt").read_text() == "alpha"
    assert any(n.endswith("b.txt") for n, *_ in a.lister(sept))

# Archives piégées : rien ne doit être écrit hors du dossier, et le dossier neuf est supprimé
piege = d / "piege.zip"
with zipfile.ZipFile(piege, "w") as zf: zf.writestr("../evade.txt", "x"); zf.writestr("ok.txt", "ok")
try: a.extraire(piege, d / "p1"); raise SystemExit("zip slip accepté")
except a.ErreurArchive: pass
assert not (d / "evade.txt").exists() and not (d / "p1").exists()
piege_tar = d / "piege.tar"
with tarfile.open(piege_tar, "w") as tf:
    i = tarfile.TarInfo("../evade2.txt"); i.size = 1; tf.addfile(i, io.BytesIO(b"x"))
try: a.extraire(piege_tar, d / "p2"); raise SystemExit("tar slip accepté")
except a.ErreurArchive: pass
assert not (d / "evade2.txt").exists()
lien = d / "lien.tar"
with tarfile.open(lien, "w") as tf:
    i = tarfile.TarInfo("l"); i.type = tarfile.SYMTYPE; i.linkname = "/etc/passwd"; tf.addfile(i)
try: a.extraire(lien, d / "p3"); raise SystemExit("lien vers l'extérieur accepté")
except a.ErreurArchive: pass
# Fichier corrompu
(d / "casse.zip").write_bytes(b"pas un zip")
try: a.lister(d / "casse.zip"); raise SystemExit("zip corrompu accepté")
except a.ErreurArchive: pass
assert a.dossier_libre(d, "sortie").name == "sortie (2)"

# Ligne de commande
r = subprocess.run([str(chemin), "--extraire", str(z)], capture_output=True, text=True)
assert r.returncode == 0 and (d / "src (2)" / "src/a.txt").exists(), r.stdout + r.stderr
# Fenêtre
Gtk, Gio, Archives = a.interface()
app = Gtk.Application(application_id="org.pontis.TestArchives", flags=Gio.ApplicationFlags.NON_UNIQUE)
fen = Archives(app, str(z)); assert len(fen.store) >= 3 and "éléments" in fen.etat.get_text()
print("Archives : OK")
