#!/usr/bin/env python3
import pathlib, struct, subprocess, sys, tempfile, zipfile
outil = pathlib.Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-apk-paquet"
def apk(chemin, utf8):
    chaines = ["package", "manifest", "com.exemple.jeu"]
    corps, pos = b"", []
    for c in chaines:
        pos.append(len(corps))
        corps += bytes([len(c), len(c)]) + c.encode() + b"\0" if utf8 else struct.pack("<H", len(c)) + c.encode("utf-16le") + b"\0\0"
    corps += b"\0" * (-len(corps) % 4)
    debut = 28 + 4 * len(chaines)
    reserve = struct.pack("<HHIIIIII", 1, 28, debut + len(corps), len(chaines), 0, 0x100 if utf8 else 0, debut, 0)
    reserve += b"".join(struct.pack("<I", p) for p in pos) + corps
    balise = struct.pack("<HHIIIIIHHHHHH", 0x102, 16, 56, 1, 0xFFFFFFFF, 0xFFFFFFFF, 1, 20, 20, 1, 0, 0, 0)
    balise += struct.pack("<IIIHBBI", 0xFFFFFFFF, 0, 2, 8, 0, 3, 2)
    xml = struct.pack("<HHI", 3, 8, 8 + len(reserve) + len(balise)) + reserve + balise
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("AndroidManifest.xml", xml)
echec = 0
with tempfile.TemporaryDirectory() as t:
    for utf8 in (True, False):
        f = f"{t}/a.apk"; apk(f, utf8)
        r = subprocess.run([sys.executable, str(outil), f], capture_output=True, text=True).stdout.strip()
        print("ok   " if r == "com.exemple.jeu" else "ÉCHEC", "utf8" if utf8 else "utf16", r); echec |= r != "com.exemple.jeu"
sys.exit(echec)
