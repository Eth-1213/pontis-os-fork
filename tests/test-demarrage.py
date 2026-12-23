#!/usr/bin/env python3
"""Animation de démarrage : le moteur compile et dessine, le lanceur choisit la bonne version.
Nécessite gcc et les en-têtes du noyau ; aucun écran."""
import os, pathlib, shutil, subprocess, tempfile

R = pathlib.Path(__file__).resolve().parents[1]
I = R / "config/includes.chroot"
grains = I / "usr/local/share/pontis/demarrage/grains.bin"
d = pathlib.Path(tempfile.mkdtemp())

assert grains.stat().st_size == 40000 * 18 * 4
subprocess.run(["gcc", "-O3", "-ffast-math", "-Wall", "-Wextra", "-Werror", "-o", d / "moteur",
                I / "usr/local/src/pontis-demarrage.c", "-lm", "-lpthread"], check=True)

def image(t, l=640, h=400):
    subprocess.run([d / "moteur", grains, "--image", str(t), str(l), str(h), d / "i.ppm"], check=True,
                   capture_output=True)
    brut = (d / "i.ppm").read_bytes().split(b"\n", 3)[3]
    assert len(brut) == l * h * 3
    return brut

assert max(image(0)) == 0                                   # départ : écran noir
milieu = image(3.0); assert 2 < sum(milieu) / len(milieu) < 60  # les grains qui se rassemblent
p = image(12); blanc = sum(1 for o in p[::3] if o == 255)
assert 0.005 < blanc / (640 * 400) < 0.05                    # le P, blanc, au centre
assert max(p[:640 * 3 * 20]) == 0

# le lanceur : long au premier démarrage, court ensuite, rien sans écran
(d / "faux").write_text('#!/bin/sh\necho "$2" >> "$(dirname "$0")/vitesses"\n'); (d / "faux").chmod(0o755)
(d / "dri").mkdir()
(d / "bin").mkdir(); (d / "bin/plymouth").write_text("#!/bin/sh\n"); (d / "bin/plymouth").chmod(0o755)
env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", PONTIS_GRAINS=str(grains),
           PONTIS_MOTEUR=str(d / "faux"), PONTIS_EFIVARS=str(d / "efivars"), PONTIS_REPERE=str(d / "etat/vu"), PONTIS_ECRANS=str(d / "dri"))
lancer = lambda: subprocess.run([I / "usr/local/bin/pontis-demarrage"], env=env, check=True)
lancer(); assert not (d / "vitesses").exists()
(d / "dri/card0").touch()
lancer(); lancer()
assert (d / "vitesses").read_text().split() == ["1", "1.2"]

(d / "efivars").mkdir(); (d / "efivars/PontisJoue-x").touch()
lancer(); assert len((d / "vitesses").read_text().split()) == 2   # déjà jouée par Pontis Boot

arch = os.uname().machine          # les en-têtes de gnu-efi n'existent que pour la machine courante
if shutil.which("clang") and shutil.which("lld-link") and pathlib.Path(f"/usr/include/efi/{arch}").is_dir():
    subprocess.run(["bash", R / "tools/pontis-boot", d / "boot.efi", arch], check=True)
    assert (d / "boot.efi").read_bytes()[:2] == b"MZ"
else:
    print("démarrage : Pontis Boot non compilé (clang, lld ou gnu-efi absent)")

theme = I / "usr/share/plymouth/themes/pontis"
assert '"logo.png"' in (theme / "pontis.script").read_text() and (theme / "logo.png").is_file()
assert all((theme / f"c{i}.png").is_file() for i in range(144))     # écran de chargement
assert "Before=display-manager.service" in (I / "etc/systemd/system/pontis-demarrage.service").read_text()
assert "! -name '*.bin'" in (R / "build.sh").read_text()      # la conversion des fins de ligne épargne les grains
assert "--retain-splash" in (I / "etc/systemd/system/plymouth-quit.service.d/pontis.conf").read_text()
assert "video_bochs" in (R / "build.sh").read_text()        # retiré du menu : pas d'erreur à l'écran

# page de connexion : thème choisi, images de l'ouverture au complet et transparentes à la fin
T = I / "usr/share/sddm/themes/pontis"
assert "Current=pontis" in (I / "etc/sddm.conf.d/zz-pontis.conf").read_text()
qml = (T / "Main.qml").read_text()
assert "sddm.login(" in qml and "nombre: 30" in qml and "labwc" in qml
assert all((T / f"ouverture/o{i}.png").is_file() for i in range(30))
assert (I / "usr/share/wallpapers/Pontis/pont.png").is_file()
assert all((T / f).is_file() and f'"{f}"' in qml for f in ("flou.png", "devant.png"))
# « page.k » doit appartenir à la page elle-même, sinon l'heure et le verre disparaissent
assert "\n    readonly property real k:" in qml
assert (T / "fond.png").is_file() and "background=fond.png" in (T / "theme.conf").read_text()

print("démarrage : ok")

# clavier du bureau = clavier du système ; session d'essai jamais verrouillée toute seule
c = R / "config/includes.chroot"
assert "XKB_DEFAULT_" in (c / "etc/profile.d/pontis-clavier.sh").read_text()
assert "/run/live/medium" in (c / "usr/local/bin/pontis-parametres").read_text()
assert '"--indicator-idle-visible"' in (c / "usr/local/bin/pontis-verrouiller").read_text()
assert (c / "etc/calamares/branding/pontis/branding.desc").is_file()
assert "EnvironmentFile=-/etc/default/locale" in (c / "etc/systemd/system/sddm.service.d/pontis-langue.conf").read_text()
assert "pontis-bureau-pret" in (c / "usr/local/bin/pontis-bienvenue").read_text()
assert "assistant_attendu" in (c / "usr/local/bin/pontis-shell").read_text()
