import importlib.machinery, importlib.util, os, stat, sys, tempfile
from pathlib import Path
rac = Path(__file__).resolve().parent.parent
chemin = rac / "config/includes.chroot/usr/local/bin/pontis-verrouiller"
l = importlib.machinery.SourceFileLoader("verr", str(chemin)); s = importlib.util.spec_from_loader("verr", l)
v = importlib.util.module_from_spec(s); l.exec_module(v)

assert v.couleur_valide("#AABBCC") == "aabbcc" and v.couleur_valide("101335") == "101335"
for mauvais in ("", "red", "#12345", "#12345g", "101335; rm -rf /", "-d", None, "#1234567"):
    assert v.couleur_valide(mauvais) is None, mauvais

d = Path(tempfile.mkdtemp())
(d / "t.css").write_text("@define-color panel #0a0b0c;\n@define-color ink zzz;\n@define-color accent #112233;\n")
t = v.lire_theme(d / "t.css")
assert t == {"panel": "0a0b0c", "ink": v.DEFAUTS["ink"], "accent": "112233"}, t
assert v.lire_theme(d / "absent.css") == v.DEFAUTS

a = v.arguments(t)
assert a[0] == "swaylock" and "-f" in a and "-e" in a and "0a0b0c" in a and "-i" not in a
assert "-f" not in v.arguments(t, attendre=True)
assert v.arguments(t, image="/x/y.png")[-4:-2] == ["-i", "/x/y.png"]
assert all(isinstance(x, str) for x in a)

# faux swaylock : enregistre ses arguments
b = d / "bin"; b.mkdir()
for nom, corps in (("swaylock", f'#!/bin/sh\necho "$@" > {d}/args\n'), ("notify-send", f'#!/bin/sh\necho "$@" > {d}/notif\n'),
                   ("pgrep", f'#!/bin/sh\n[ -e {d}/actif ] && exit 0\nexit 1\n')):
    (b / nom).write_text(corps); (b / nom).chmod(0o755)
os.environ["PATH"] = f"{b}:{os.environ['PATH']}"
os.environ["XDG_CONFIG_HOME"] = str(d / "cfg")
v.CONFIG = d / "cfg/pontis"; v.CONFIG.mkdir(parents=True)
(v.CONFIG / "pulsar.css").write_text("@define-color panel #010203;\n")
assert v.main([]) == 0 and "010203" in (d / "args").read_text()
(d / "args").unlink(); (d / "actif").write_text("")
assert v.main([]) == 0 and not (d / "args").exists(), "ne doit pas empiler deux verrous"
(d / "actif").unlink()
# fond : seulement image ordinaire
(v.CONFIG / "fond").write_text(str(d / "img.png")); assert v.fond_image() is None
(d / "img.png").write_bytes(b"x"); assert v.fond_image() == str(d / "img.png")
(v.CONFIG / "fond").write_text(str(d / "t.css")); assert v.fond_image() is None
# swaylock absent
v.shutil.which = lambda n: None
assert v.main([]) == 1 and (d / "notif").exists()
print("OK verrouiller")
