#!/usr/bin/python3
"""pontis-bureau choisit Wayfire avec une carte 3D, labwc sinon, et revient à labwc si Wayfire échoue."""
import os
from pathlib import Path
import subprocess
import tempfile

R = Path(__file__).resolve().parents[1]
C = R / "config/includes.chroot/usr/local"


def essai(pilote=None, features="", wayfire="exit 0", force=None, environnement=""):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        if pilote:
            carte = t / "sys/class/drm/card0/device"
            carte.mkdir(parents=True)
            (t / pilote).mkdir()
            (carte / "driver").symlink_to(t / pilote)
            (carte / "features").write_text(features)
        for nom, fin in (("wayfire", wayfire), ("labwc", "exit 0")):
            (t / nom).write_text(f'#!/bin/sh\necho "{nom} $PONTIS_FLOU $LANG" >> {t}/j\n{fin}\n')
            (t / nom).chmod(0o755)
        (t / "greffons").mkdir()
        (t / "greffons/libpontis-flou.so").write_text("")
        (t / "config/labwc").mkdir(parents=True)
        (t / "config/labwc/environment").write_text(environnement)
        env = {"PATH": f"{t}:{os.environ['PATH']}", "HOME": str(t), "XDG_CONFIG_HOME": str(t / "config"),
               "PONTIS_SYS": str(t / "sys"), "PONTIS_GREFFONS": str(t / "greffons"), "LANG": "C",
               "PONTIS_WAYFIRE": str(C / "share/pontis/wayfire"), "PONTIS_ANIMATION": str(t / "absente")}
        if force:
            env["PONTIS_SESSION"] = force
        r = subprocess.run(["sh", C / "bin/pontis-bureau"], env=env, stderr=subprocess.DEVNULL)
        copie = t / "config/pontis/wayfire.ini"
        return r.returncode, [ligne.split() for ligne in (t / "j").read_text().splitlines()], copie.exists()


assert essai() == (0, [["labwc", "C"]], False), "sans carte : labwc, sans flou réel"
for pilote in ("i915", "amdgpu", "nouveau"):
    assert essai(pilote) == (0, [["wayfire", "reel", "C"]], True)
assert essai("virtio_gpu", "0100")[1] == [["labwc", "C"]], "machine virtuelle sans 3D"
assert essai("virtio_gpu", "1100")[1] == [["wayfire", "reel", "C"]], "machine virtuelle avec 3D"
assert essai("bochs-drm")[1] == [["labwc", "C"]]
assert essai("i915", force="labwc")[1] == [["labwc", "C"]]
assert essai(force="wayfire")[1] == [["wayfire", "reel", "C"]]
assert essai("i915", environnement="LANG=fr_CH.UTF-8\n")[1] == [["wayfire", "reel", "fr_CH.UTF-8"]]
# Wayfire qui ne démarre pas ou qui plante : labwc prend la suite, sans le flou réel
for fin in ("exit 255", "kill -SEGV $$"):
    assert essai("i915", wayfire=fin)[1] == [["wayfire", "reel", "C"], ["labwc", "C"]]
assert essai("i915", wayfire="kill -TERM $$")[:2] == (143, [["wayfire", "reel", "C"]]), "fermeture demandée"

hook = (R / "config/hooks/normal/0100-pontis.hook.chroot").read_text()
assert "pontis-wayfire.sh /usr/local/lib/pontis/wayfire" in hook
assert "\nwayfire\n" in (R / "config/package-lists/pontis.list.chroot").read_text()
shell = (C / "bin/pontis-shell").read_text()
assert 'commande("pontis-fermer-session")' in shell and '"labwc", "--exit"' not in shell
# les mêmes programmes démarrent dans les deux sessions
def lances(chemin):
    return [l.strip().rstrip("&").strip() for l in chemin.read_text().splitlines()
            if l.strip().startswith("pontis-")]
assert lances(C / "share/pontis/wayfire/demarrer") == lances(R / "config/includes.chroot/etc/xdg/labwc/autostart")
print("choix de la session : ok")
