"""L'installateur Pontis : garde-fous du moteur, séquence d'installation simulée, pages et animation."""
import importlib.machinery, importlib.util, json, os, sys, tempfile, time
from pathlib import Path

racine = Path(__file__).resolve().parent.parent / "config/includes.chroot"
os.environ["PONTIS_THEME"] = str(racine / "usr/share/plymouth/themes/pontis")
os.environ["PONTIS_IMAGES"] = str(racine / "usr/share/pontis/installation")
os.environ["PONTIS_MOTEUR"] = str(racine / "usr/local/sbin/pontis-installateur-moteur")
dossier = Path(tempfile.mkdtemp())
os.environ["XDG_CONFIG_HOME"] = str(dossier / "config")


def charger(nom, chemin):
    charge = importlib.machinery.SourceFileLoader(nom, str(chemin))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(nom, charge))
    charge.exec_module(module)
    return module


moteur = charger("moteur", os.environ["PONTIS_MOTEUR"])

# ---------- disques : jamais la clé, jamais un disque trop petit ----------
G = 1000 ** 3
appareils = [
    {"name": "sda", "path": "/dev/sda", "size": 64 * G, "type": "disk", "tran": "usb", "rm": True, "ro": False,
     "children": [{"mountpoints": ["/run/live/medium"]}]},
    {"name": "nvme0n1", "path": "/dev/nvme0n1", "size": 512 * G, "type": "disk", "tran": "nvme", "model": "SSD "},
    {"name": "sdb", "path": "/dev/sdb", "size": 8 * G, "type": "disk"},
    {"name": "sr0", "path": "/dev/sr0", "size": 20 * G, "type": "rom"},
    {"name": "zram0", "path": "/dev/zram0", "size": 20 * G, "type": "disk"},
    {"name": "vdb", "path": "/dev/vdb", "size": 20 * G, "type": "disk", "mountpoints": ["/run/live/medium"]},
    {"name": "sdc", "path": "/dev/sdc", "size": str(1000 * G), "type": "disk", "tran": "usb"}]
trouves = moteur.disques(appareils)
assert [d["chemin"] for d in trouves] == ["/dev/nvme0n1", "/dev/sdc"], trouves
assert trouves[0] == {"chemin": "/dev/nvme0n1", "taille": 512 * G, "modele": "SSD", "externe": False}
assert moteur.partition("/dev/nvme0n1", 2) == "/dev/nvme0n1p2" and moteur.partition("/dev/vda", 1) == "/dev/vda1"

bon = {"disque": "/dev/nvme0n1", "identifiant": "alex", "nom": "Alex", "mot_de_passe": "secret",
       "langue": "en", "clavier": ["ch", "fr"]}
moteur.verifier(bon, trouves)
for champ, valeur in (("disque", "/dev/sda"), ("identifiant", "root"), ("identifiant", "-x"), ("nom", "a:b"),
                      ("nom", " "), ("mot_de_passe", ""), ("mot_de_passe", "a\nroot:x"), ("langue", "xx"),
                      ("clavier", ["zz", ""])):
    try:
        moteur.verifier({**bon, champ: valeur}, trouves)
    except moteur.Erreur:
        continue
    raise AssertionError(f"accepté à tort : {champ}={valeur!r}")


# ---------- la séquence, sans rien lancer ----------
class Faux:
    def __init__(self, cible, rate=None):
        self.commandes, self.entrees, self.cible, self.rate = [], [], Path(cible), rate

    def __call__(self, *commande, entree=None, facultatif=False):
        self.commandes.append(" ".join(commande))
        self.entrees.append(entree)
        if self.rate and self.rate in commande:
            if facultatif:
                return False
            raise moteur.Erreur("échec voulu")
        return True

    def lire(self, *commande):
        if commande[0] == "lsblk":
            return "/dev/vda\n/dev/vda1"
        if commande[0] == "blkid":
            return "UUID-" + commande[-1][-1]
        return "live-boot ii \ncalamares ii \nlive-tools rc \n"

    def copier(self, cible, debut, fin):
        self.commandes.append("copie")
        (Path(cible) / "etc/default").mkdir(parents=True, exist_ok=True)
        (Path(cible) / "etc/default/grub").write_text("#GRUB_DISABLE_OS_PROBER=false\n")
        (Path(cible) / "etc/group").write_text("users:x:100:\nsudo:x:27:\nvideo:x:44:\n")


# une commande facultative absente de l'image ne fait pas échouer l'installation
lanceur = moteur.Systeme.__new__(moteur.Systeme)
lanceur.journal = open(Path(dossier) / "journal.log", "w")
assert lanceur("pontis-commande-absente", facultatif=True) is False
try:
    lanceur("pontis-commande-absente")
    raise AssertionError("une commande obligatoire absente doit faire échouer")
except moteur.Erreur:
    pass
choix = {**bon, "disque": "/dev/vda"}
for efi, architecture in ((True, "arm64"), (False, "amd64")):
    cible = tempfile.mkdtemp(dir=dossier)
    faux = Faux(cible)
    moteur.installer(choix, faux, efi, architecture, cible)
    texte = "\n".join(faux.commandes)
    ordre = ["sgdisk --zap-all", "mkfs.ext4", "copie", "useradd", "chpasswd", "purge", "update-initramfs",
             "grub-install", "update-grub", f"umount {cible}"]
    places = [texte.index(m) for m in ordre]
    assert places == sorted(places), texte
    assert "secret" not in texte and "alex:secret\n" in faux.entrees                   # jamais en argument
    assert "purge live-boot calamares\n" in texte + "\n", texte                        # pas les absents
    assert "-G users,sudo,video alex" in texte and "passwd -l root" in texte
    assert ("mkfs.vfat" in texte) == efi and ("i386-pc /dev/vda" in texte) == (not efi)
    lire = lambda f: (Path(cible) / f).read_text()
    assert "UUID=UUID-2 / ext4" in lire("etc/fstab") and ("/boot/efi vfat" in lire("etc/fstab")) == efi
    assert "LANG=en_US.UTF-8" in lire("etc/locale.conf") and "LC_TIME=en_GB.UTF-8" in lire("etc/locale.conf")
    assert 'XKBLAYOUT="ch"' in lire("etc/default/keyboard") and 'XKBVARIANT="fr"' in lire("etc/default/keyboard")
    assert lire("etc/hostname") == "alex-pontis\n"
    assert os.readlink(Path(cible) / "etc/localtime") == "/usr/share/zoneinfo/Europe/Zurich"
    assert "\nGRUB_DISABLE_OS_PROBER" in "\n" + lire("etc/default/grub")

# un échec démonte quand même tout ; les deux chargeurs ratés arrêtent l'installation
for rate in ("useradd", "grub-install"):
    cible = tempfile.mkdtemp(dir=dossier)
    faux = Faux(cible, rate)
    try:
        moteur.installer(choix, faux, True, "arm64", cible)
        raise AssertionError("l'échec aurait dû remonter")
    except moteur.Erreur:
        pass
    assert f"umount {cible}" in faux.commandes, faux.commandes

# ---------- à côté de Windows ----------
EFI, DONNEES = moteur.GUID_EFI, moteur.GUID_DONNEES
table = {"path": "/dev/nvme0n1", "pttype": "gpt", "log-sec": 512, "children": [
    {"path": "/dev/nvme0n1p1", "parttype": EFI, "fstype": "vfat", "partn": 1, "start": 2048, "size": 104857600},
    {"path": "/dev/nvme0n1p3", "parttype": DONNEES, "fstype": "ntfs", "partn": 3, "start": 239616, "size": 500 * G},
    {"path": "/dev/nvme0n1p4", "parttype": "de94bba4", "fstype": "ntfs", "partn": 4, "start": 999, "size": 700 * 10**6}]}
oui = lambda _p: True
w = moteur.windows_sur(table, lambda _p: ("ok", 80 * G), oui)
assert w["etat"] == "ok" and w["partition"] == "/dev/nvme0n1p3" and w["maximum_pontis"] == 410 * G, w
assert moteur.windows_sur(table, lambda _p: ("ferme", 0), oui)["etat"] == "ferme"
assert moteur.windows_sur(table, lambda _p: ("ok", 480 * G), oui)["etat"] == "plein"
assert moteur.windows_sur(table, lambda _p: ("ok", 0), lambda _p: False) is None
assert moteur.windows_sur({**table, "pttype": "dos"}, lambda _p: ("ok", 0), oui) is None
chiffre = json.loads(json.dumps(table))
chiffre["children"][1]["fstype"] = "BitLocker"
assert moteur.windows_sur(chiffre, None, oui)["etat"] == "bitlocker"

double = {**bon, "mode": "cote", "taille": 200 * G}
avec = [{**trouves[0], "windows": w}]
moteur.verifier(double, avec)
for faux_choix, liste in (({**double, "taille": 10 * G}, avec), ({**double, "taille": 450 * G}, avec),
                          ({**double, "taille": "200"}, avec), (double, [{**trouves[0], "windows": None}]),
                          (double, [{**trouves[0], "windows": {**w, "etat": "ferme"}}]),
                          ({**double, "mode": "autre"}, avec)):
    try:
        moteur.verifier(faux_choix, liste)
    except moteur.Erreur:
        continue
    raise AssertionError(f"accepté à tort : {faux_choix}")

cible = tempfile.mkdtemp(dir=dossier)
faux = Faux(cible)
moteur.installer(double, faux, True, "amd64", cible, w)
texte = "\n".join(faux.commandes)
for interdit in ("wipefs", "--zap-all", "mkfs.vfat", "--removable", "nvme0n1p3\nmkfs"):
    assert interdit not in texte, (interdit, texte)
assert [c for c in faux.commandes if c.startswith("mkfs")] == ["mkfs.ext4 -F -q -L Pontis /dev/nvme0n1p2"], texte
neuf = 300 * G // moteur.MIO * moteur.MIO
assert f"ntfsresize --no-progress-bar --size {neuf} /dev/nvme0n1p3" in texte
assert texte.index("--no-action") < texte.index(f"--no-progress-bar --size {neuf}") < texte.index("-N 3")
assert f",{neuf // 512}\n" in faux.entrees
assert f"sgdisk -n 2:{239616 + neuf // 512}:{239616 + 500 * G // 512 - 1} " in texte, texte
assert "mount /dev/nvme0n1p1 " + cible + "/boot/efi" in texte and "hwclock" not in texte     # l'horloge de Windows n'est pas réécrite
assert "bootmgfw.efi" in (Path(cible) / "etc/grub.d/40_pontis_windows").read_text()
assert "GRUB_DISABLE_OS_PROBER=true" in (Path(cible) / "etc/default/grub").read_text()
assert "LOCAL" in (Path(cible) / "etc/adjtime").read_text()
# si la réduction échoue, on s'arrête avant de toucher à la table des partitions
faux = Faux(cible, "ntfsresize")
try:
    moteur.installer(double, faux, True, "amd64", cible, w)
    raise AssertionError("l'échec aurait dû remonter")
except moteur.Erreur:
    pass
assert not any(c.startswith(("sfdisk --no-reread", "sgdisk", "mkfs")) for c in faux.commandes), faux.commandes

# ---------- l'interface ----------
# un faux moteur : quelques étapes, puis la fin (ou une erreur)
faux_moteur = dossier / "faux.py"
faux_moteur.write_text("import json,sys,time\n"
                       "c=json.loads(sys.stdin.readline())\n"
                       f"open({str(dossier / 'choix.json')!r},'w').write(json.dumps(c))\n"
                       "for p in (1,40,80,100): print('ETAPE',p,'x',flush=True); time.sleep(.2)\n"
                       "print('TERMINE') if c['disque']=='/dev/vda' else (print('ERREUR disque refusé'),sys.exit(1))\n")
os.environ["PONTIS_COMMANDE"] = f"{sys.executable} {faux_moteur}"
ui = charger("installateur", racine / "usr/local/bin/pontis-installateur")
from gi.repository import Gtk

ui.appliquer_clavier("ch", "")
assert "XKB_DEFAULT_LAYOUT=ch" in (dossier / "config/labwc/environment").read_text()
assert ui.identifiant("Élise Martin", moteur.NOMS_RESERVES) == "elise"
assert ui.identifiant("Root", moteur.NOMS_RESERVES) == "root1" and ui.identifiant("123 !", set()) == "pontis"
for cle in ui.T["en"]:
    assert all(cle in t for t in ui.T.values()), cle

images = Path(os.environ.get("PONTIS_CAPTURES") or dossier)
images.mkdir(exist_ok=True)


def tourner(secondes):
    fin = time.time() + secondes
    while time.time() < fin:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(.005)


def capture(fenetre, nom):
    tourner(.6)
    a = fenetre.get_allocation()
    s = ui.cairo.ImageSurface(ui.cairo.FORMAT_RGB24, a.width, a.height)
    fenetre.draw(ui.cairo.Context(s))
    s.write_to_png(str(images / f"{nom}.png"))


def essai(disque, langue):
    f = ui.Installateur(disques=[{"chemin": disque, "taille": 512 * G, "modele": "", "externe": False},
                                 {"chemin": "/dev/sdz", "taille": 1000 * G, "modele": "Kit", "externe": True}])
    f.show_all()
    assert f.langue == "en" and f.clavier == ("ch", "fr")
    capture(f, "1-langue")
    f.choisir_langue(langue)
    f.montrer("disque")
    assert not f.suite.get_sensitive()                       # deux disques : rien n'est choisi d'office
    f.choisir_disque(disque)
    assert f.suite.get_sensitive()
    capture(f, "2-disque")
    f.montrer("compte")
    nom, passe, encore = f.champs
    nom.set_text("Alex")
    passe.set_text("abc")
    encore.set_text("abc")
    assert not f.suite.get_sensitive() and f.avis.get_text() == f.t("court")
    passe.set_text("secret")
    encore.set_text("secreu")
    assert not f.suite.get_sensitive() and f.avis.get_text() == f.t("differents")
    encore.set_text("secret")
    assert f.suite.get_sensitive()
    capture(f, "3-compte")
    f.montrer("confirmer")
    capture(f, "4-confirmer")
    f.lancer()
    assert f.passe == ""
    tourner(1)
    capture(f, "5-trajet")
    tourner(3)
    capture(f, "6-installation")
    return f


f = ui.Installateur(disques=[])
f.ouvrir()
f.show_all()
tourner(.3)
assert f.phase == "entree" and f.colonne.get_opacity() < .1
tourner(1.2)
assert f.phase == "questions" and f.colonne.get_opacity() == 1 and f.colonne.get_margin_start() == f.marge()
capture(f, "0-ouvert")
f.destroy()

# à côté de Windows : la barre, puis la confirmation
dw = {"chemin": "/dev/vda", "taille": 512 * G, "modele": "", "externe": False,
      "windows": {**w, "octets": 512 * G, "maximum_pontis": 420 * G}}
f = ui.Installateur(disques=[dw])
f.show_all()
f.montrer("disque")
assert f.mode == "cote" and 210 * G < f.taille < 220 * G and f.suite.get_sensitive()
f.montrer("compte")                                        # revenir en arrière ne choisit pas d'effacer
f.montrer("partage")
assert f.mode == "cote"
capture(f, "9-partage")
f.regler(1)
assert f.taille == moteur.PART_MIN
f.regler(10 ** 15)
assert f.taille == 420 * G
f.regler(215 * G)
f.nom, f.passe = "Alex", "secret"
assert f.choix()["mode"] == "cote" and f.choix()["taille"] == 215 * G
moteur.verifier(f.choix(), [dw])
f.montrer("confirmer")
capture(f, "10-confirmer-cote")
f.choisir_mode("entier")
assert f.choix()["mode"] == "entier" and "taille" not in f.choix()
f.destroy()
f = ui.Installateur(disques=[{**dw, "windows": {**w, "etat": "ferme"}}])
f.show_all()
f.montrer("disque")
assert not f.suite.get_sensitive()                        # rien n'est effacé sans qu'on le demande
capture(f, "11-ferme")
f.choisir_mode("entier")
assert f.suite.get_sensitive()
f.destroy()

f = essai("/dev/vda", "en")
envoye = json.loads((dossier / "choix.json").read_text())
assert envoye == {"mode": "entier", "disque": "/dev/vda", "langue": "en", "clavier": ["ch", "fr"], "nom": "Alex",
                  "identifiant": "alex", "mot_de_passe": "secret"}
tourner(5)
assert f.phase == "fin", (f.phase, f.affiche, f.pourcent)
tourner(2.5)
capture(f, "7-fin")
k, dx, dy = f.repere()
assert f.bouton_dessine(dx + 640 * k, dy + 646 * k) and not f.bouton_dessine(5, 5)
f.destroy()

f = essai("/dev/bad", "fr")
assert f.phase == "echec" and "refusé" in f.erreur, (f.phase, f.erreur)
capture(f, "8-echec")
print("installateur : ok")
