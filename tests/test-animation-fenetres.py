#!/usr/bin/python3
"""pontis-bureau : animation des fenêtres chargée si elle existe, et reprise sans elle après un plantage."""
import os
from pathlib import Path
import subprocess
import tempfile

R = Path(__file__).resolve().parents[1]
B = R / "config/includes.chroot/usr/local/bin/pontis-bureau"


def essai(code, animation=True):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "anim.so").write_text("") if animation else None
        # faux labwc : note s'il a reçu l'animation, et s'arrête avec le code voulu quand il l'a
        (t / "labwc").write_text(f'#!/bin/sh\nif [ -n "$LD_PRELOAD" ]; then echo avec "$@" >> {t}/j; {code}; fi\necho sans "$@" >> {t}/j\n')
        (t / "labwc").chmod(0o755)
        env = {"PATH": f"{t}:{os.environ['PATH']}", "PONTIS_ANIMATION": str(t / "anim.so"), "PONTIS_SESSION": "labwc",
               "HOME": str(t)}
        r = subprocess.run(["sh", B, "-s", "x"], env=env, stderr=subprocess.DEVNULL)
        return r.returncode, (t / "j").read_text().splitlines()


assert essai("exit 0") == (0, ["avec -s x"])
assert essai("exit 1") == (1, ["avec -s x"])
assert essai("kill -SEGV $$") == (0, ["avec -s x", "sans -s x"])
assert essai("kill -ABRT $$") == (0, ["avec -s x", "sans -s x"])
assert essai("kill -TERM $$") == (143, ["avec -s x"]), "fermeture de session demandée"
assert essai("exit 0", animation=False) == (0, ["sans -s x"])
hook = (R / "config/hooks/normal/0100-pontis.hook.chroot").read_text()
assert "Exec=/usr/local/bin/pontis-bureau" in hook and "pontis-fenetres.sh /usr/local/lib/pontis/fenetres.so" in hook
source = (R / "config/includes.chroot/usr/local/src/pontis-fenetres.c").read_text()
shell = (R / "config/includes.chroot/usr/local/bin/pontis-shell").read_text()
for mot in ("pontis-dock", "fond.png", '"pontis-applications"'):
    assert mot in source
assert "pontis-dock" in shell and 'f"fond {x0} {y0}"' in shell and '"carte "' in shell
print("animation des fenêtres : ok")
