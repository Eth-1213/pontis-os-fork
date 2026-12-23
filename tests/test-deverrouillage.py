#!/usr/bin/python3
"""L'éclatement en grains : moteur C (compilé ici) et branchements. GPL-3.0."""
import ctypes, subprocess, tempfile
from array import array
from pathlib import Path

R = Path(__file__).resolve().parents[1]
I = R / "config/includes.chroot"
W, H = 320, 200

with tempfile.TemporaryDirectory() as d:
    so = f"{d}/grains.so"
    subprocess.run(["gcc", "-O2", "-Wall", "-Werror", "-shared", "-fPIC", "-o", so,
                    str(I / "usr/local/src/pontis-grains.c"), "-lm"], check=True)
    moteur = ctypes.CDLL(so)
    page = (ctypes.c_uint32 * (W * H))(*([0xff336699] * (W * H)))
    vue = (ctypes.c_uint32 * (W * H))()

    def transparence(q):
        moteur.grains(page, vue, W, H, ctypes.c_float(q))
        return sum((p >> 24) < 40 for p in vue) / (W * H)

    moteur.grains(page, vue, W, H, ctypes.c_float(0))
    assert all(p == 0xff336699 for p in vue), "au départ, la page entière"
    mi = transparence(.5)
    assert .1 < mi < .9, mi                      # à mi-chemin, on voit le bureau entre les grains
    assert transparence(1.0) == 1.0, "à la fin, plus rien devant le bureau"

qml = (I / "usr/share/sddm/themes/pontis/Main.qml").read_text()
prog = (I / "usr/local/bin/pontis-deverrouillage").read_text()
compile(prog, "pontis-deverrouillage", "exec")
assert "/tmp/pontis-connexion.png" in qml and "/tmp/pontis-connexion.png" in prog
assert "\npontis-deverrouillage\n" in (I / "etc/xdg/labwc/autostart").read_text()
assert "grains.so" in (R / "config/hooks/normal/0100-pontis.hook.chroot").read_text()
shell = (I / "usr/local/bin/pontis-shell").read_text()
assert "pontis-bureau-pret" in shell and "pontis-bureau-pret" in prog, "l'explosion attend le bureau"
print("déverrouillage : ok")

# la connexion ne dépend pas de la photo, ne part pas deux fois, et la photo cache la longueur
assert "secours.restart()" in qml and "if (occupe) return" in qml and 'mdp.text = "00000000"' in qml
