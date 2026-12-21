#!/usr/bin/python3
"""Teste réseau, Bluetooth, imprimantes, disques et son avec de faux outils. Lancer : python3 tests/test-systeme.py"""
import importlib.util, os, stat, sys, tempfile
from pathlib import Path

racine = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("systeme", racine / "config/includes.chroot/usr/local/lib/pontis/systeme.py")
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)

bin_, journal = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()) / "journal"
def faux(nom, corps):
    p = bin_ / nom; p.write_text("#!/bin/sh\necho \"$0 $*\" >> '%s'\n%s\n" % (journal, corps)); p.chmod(0o755)
os.environ["PATH"] = f"{bin_}:/usr/bin:/bin"
def appels(): return journal.read_text() if journal.exists() else ""
def vider(): journal.unlink(missing_ok=True)

# ---- Réseau
assert s.separer_nmcli(r"*:Café\: Wi-Fi:80:WPA2") == ["*", "Café: Wi-Fi", "80", "WPA2"]
assert s.separer_nmcli(r"a\\b:c") == ["a\\b", "c"]
reseaux = s.analyser_wifi(":Voisin:40:WPA2\n*:Maison:70:WPA2\n:Maison:90:WPA2\n:Ouvert:55:\n::30:WPA2\n:Fort:99:--\n")
assert [r["ssid"] for r in reseaux] == ["Maison", "Fort", "Ouvert", "Voisin"], reseaux  # actif d'abord, puis signal
assert reseaux[0]["actif"] and reseaux[1]["securise"] is False and reseaux[3]["securise"]  # « Fort » est ouvert, « Voisin » protégé
assert not [r for r in reseaux if r["ssid"] == ""]                    # réseaux masqués ignorés
faux("nmcli", r'''case "$*" in
 "radio wifi") echo enabled;;
 *"dev wifi list"*) printf '*:Maison:70:WPA2\n:Café\\: Wi-Fi:80:WPA2\n';;
 "-t -f NAME,TYPE connection show") printf 'Maison:802-11-wireless\nFilaire:802-3-ethernet\nCafé\\: Wi-Fi:802-11-wireless\n';;
 "connection delete id Maison") ;;
 "connection delete id Inconnu") echo "Error: unknown connection" >&2; exit 10;;
 *"wifi connect"*) read mdp; [ "$mdp" = "bonmdp" ] || { echo "Error: Connection activation failed" >&2; exit 4; };;
esac''')
assert s.wifi_actif() and [r["ssid"] for r in s.wifi_liste()] == ["Maison", "Café: Wi-Fi"]
assert s.wifi_connus() == {"Maison", "Café: Wi-Fi"}
vider(); s.wifi_connecter("Café: Wi-Fi", "bonmdp")
assert "bonmdp" not in appels(), "le mot de passe ne doit jamais apparaître dans les arguments"
try: s.wifi_connecter("Maison", "mauvais"); raise SystemExit("mauvais mot de passe accepté")
except s.ErreurSysteme as e: assert "activation failed" in str(e)
for mauvais in ("", "-h", "x" * 33, "a\nb"):
    try: s.wifi_connecter(mauvais); raise SystemExit(f"SSID accepté : {mauvais!r}")
    except s.ErreurSysteme: pass
s.wifi_oublier("Maison")
try: s.wifi_oublier("Inconnu"); raise SystemExit("oubli d'un réseau inconnu accepté")
except s.ErreurSysteme: pass

# ---- Bluetooth
assert s.analyser_appareils("Device AA:BB:CC:DD:EE:01 Casque Sony\n[NEW] Device aa:bb:cc:dd:ee:02 \nDevice nimporte quoi\nautre ligne") == \
    [("AA:BB:CC:DD:EE:01", "Casque Sony"), ("AA:BB:CC:DD:EE:02", "aa:bb:cc:dd:ee:02")]
assert s.analyser_info("Device X\n\tPaired: yes\n\tTrusted: no\n\tConnected: yes\n\tIcon: audio-headphones\n") == \
    dict(paired=True, connected=True, trusted=False, icon="audio-headphones")
faux("bluetoothctl", r'''case "$1" in
 show) echo "Powered: yes";;
 devices) printf 'Device AA:BB:CC:DD:EE:01 Souris\nDevice AA:BB:CC:DD:EE:02 Casque\n';;
 info) if [ "$2" = "AA:BB:CC:DD:EE:02" ]; then printf 'Paired: yes\nConnected: yes\nIcon: audio-headphones\n'; else printf 'Paired: no\nConnected: no\n'; fi;;
 pair) if [ "$2" = "AA:BB:CC:DD:EE:03" ]; then echo "Failed to pair" >&2; exit 1; fi;;
esac''')
assert s.bluetooth_actif()
appareils = s.bluetooth_liste(); assert [a["nom"] for a in appareils] == ["Casque", "Souris"] and appareils[0]["connected"]
vider(); s.bluetooth_agir("associer", "aa:bb:cc:dd:ee:01")
assert [l.split()[1:3] for l in appels().splitlines()] == [["pair", "AA:BB:CC:DD:EE:01"], ["trust", "AA:BB:CC:DD:EE:01"], ["connect", "AA:BB:CC:DD:EE:01"]]
for mauvais in ("", "pas-une-adresse", "AA:BB:CC:DD:EE:01; rm -rf /", "-h"):
    try: s.bluetooth_agir("connecter", mauvais); raise SystemExit(f"adresse acceptée : {mauvais!r}")
    except s.ErreurSysteme: pass
try: s.bluetooth_agir("associer", "AA:BB:CC:DD:EE:03"); raise SystemExit("échec d'association ignoré")
except s.ErreurSysteme as e: assert "appairage" in str(e) or "pair" in str(e).lower()
try: s.bluetooth_agir("exploser", "AA:BB:CC:DD:EE:01"); raise SystemExit("action inconnue acceptée")
except s.ErreurSysteme: pass

# ---- Imprimantes
liste = s.analyser_imprimantes("printer HP_Salon is idle.  enabled since lun.\nprinter Brother now printing Brother-3.  enabled since x\n"
                               "printer Vieille disabled since lun. -\nsystem default destination: Brother\n")
assert [(i["nom"], i["etat"], i["defaut"]) for i in liste] == [("HP_Salon", "prête", False), ("Brother", "en cours d’impression", True), ("Vieille", "désactivée", False)]
assert s.analyser_imprimantes("scheduler is running\nno system default destination\n") == []
assert s.analyser_peripheriques("network ipp\ndirect usb://HP/LaserJet?serial=1\nnetwork ipp://imprimante.local/ipp/print\nfile cups-pdf:/\nnetwork socket://10.0.0.5\n") == \
    [("usb://HP/LaserJet?serial=1", "direct"), ("ipp://imprimante.local/ipp/print", "network"), ("socket://10.0.0.5", "network")]
assert s.nom_pour_uri("ipp://imprimante.local/ipp/print") == "imprimante_local_ipp_print"
faux("lpstat", 'echo "printer Brother is idle.  enabled since x"; echo "system default destination: Brother"')
faux("lpadmin", 'exit 0'); faux("cancel", 'exit 0'); faux("lp", 'exit 0')
assert s.imprimantes_liste()[0]["nom"] == "Brother"
vider(); assert s.imprimante_ajouter("ipp://imprimante.local/ipp/print") == "imprimante_local_ipp_print"
assert "-m everywhere" in appels()
for uri in ("http://evil", "ipp://x -o y", "file:///etc/passwd"):
    try: s.imprimante_ajouter(uri); raise SystemExit(f"URI acceptée : {uri}")
    except s.ErreurSysteme: pass
for nom in ("", "a b", "-x", "a;b", "x" * 65):
    try: s.imprimante_agir("defaut", nom); raise SystemExit(f"nom accepté : {nom!r}")
    except s.ErreurSysteme: pass
vider(); s.imprimante_agir("defaut", "Brother"); s.imprimante_agir("retirer", "Brother"); s.imprimante_agir("essai", "Brother")
assert "lpadmin -d Brother" in appels() and "lpadmin -x Brother" in appels() and "lp -d Brother" in appels()
faux("lpadmin", 'echo "lpadmin: Forbidden" >&2; exit 1'); faux("pkexec", 'exit 0')       # sans droits : repli sur pkexec
vider(); s.imprimante_agir("defaut", "Brother"); assert "pkexec lpadmin -d Brother" in appels().replace(str(bin_) + "/", "")

# ---- Disques
JSON = '''{"blockdevices":[
 {"name":"loop0","path":"/dev/loop0","size":"1000","type":"loop","rm":false,"mountpoints":["/snap/x"]},
 {"name":"zram0","path":"/dev/zram0","size":"1000","type":"disk","rm":false,"mountpoints":["[SWAP]"]},
 {"name":"sda","path":"/dev/sda","size":"500107862016","type":"disk","rm":false,"model":"Samsung SSD ","children":[
   {"name":"sda1","path":"/dev/sda1","size":"536870912","type":"part","fstype":"vfat","mountpoints":["/boot/efi"],"fsused":"1000"},
   {"name":"sda2","path":"/dev/sda2","size":"499000000000","type":"part","fstype":"ext4","label":"Pontis","mountpoints":["/"],"fsused":"90000000000"}]},
 {"name":"sdb","path":"/dev/sdb","size":"32000000000","type":"disk","rm":true,"model":"USB Disk","children":[
   {"name":"sdb1","path":"/dev/sdb1","size":"31999000000","type":"part","fstype":"exfat","label":"CLE","mountpoints":["/run/media/u/CLE"],"fsused":"1000000"}]},
 {"name":"sdc","path":"/dev/sdc","size":"16000000000","type":"disk","rm":"1","fstype":"ext4","mountpoints":[null]},
 {"name":"sr0","path":"/dev/sr0","size":"1","type":"rom","rm":true}]}'''
d = s.analyser_disques(JSON)
assert [x["chemin"] for x in d] == ["/dev/sda", "/dev/sdb", "/dev/sdc"], d       # loop, zram et cd-rom ignorés
assert d[0]["nom"] == "Samsung SSD" and not d[0]["amovible"] and d[1]["amovible"] and d[2]["amovible"]
assert [p["protege"] for p in d[0]["partitions"]] == [True, True] and d[1]["partitions"][0]["montage"] == "/run/media/u/CLE"
assert d[1]["partitions"][0]["protege"] is False and d[2]["partitions"][0]["chemin"] == "/dev/sdc"   # disque sans table de partitions
try: s.analyser_disques("pas du json"); raise SystemExit("json invalide accepté")
except s.ErreurSysteme: pass
assert isinstance(s.disques_liste(), list)                                          # vrai lsblk
s.disques_liste = lambda: s.analyser_disques(JSON)
faux("udisksctl", 'exit 0')
vider(); s.disque_agir("demonter", "/dev/sdb1"); assert "unmount -b /dev/sdb1" in appels()
for chemin, action in (("/dev/sda2", "demonter"), ("/dev/sda1", "demonter"), ("/dev/sdz9", "monter"), ("../etc/passwd", "monter"),
                       ("/dev/sda", "ejecter"), ("/dev/sdb", "ejecter"), ("/dev/sdb1; reboot", "monter")):
    try: s.disque_agir(action, chemin); raise SystemExit(f"accepté : {action} {chemin}")
    except s.ErreurSysteme: pass
assert s.taille_lisible(500107862016) == "500,1 Go" and s.taille_lisible(900) == "900 o"

# ---- Son
STATUS = """PipeWire 'pipewire-0' [1.0.5]
Audio
 ├─ Devices:
 │      45. Built-in Audio                      [alsa]
 │
 ├─ Sinks:
 │  *   46. Built-in Audio Analog Stereo        [vol: 0.40]
 │      47. HDMI / DisplayPort                  [vol: 1.00 MUTED]
 │
 ├─ Sources:
 │  *   48. Built-in Audio Analog Stereo        [vol: 0.75]
 │
 ├─ Streams:
 │      60. Firefox
Video
 └─ Sinks:
"""
a = s.analyser_audio(STATUS)
assert [(x["id"], x["defaut"], x["volume"], x["muet"]) for x in a["sorties"]] == [(46, True, 40, False), (47, False, 100, True)], a
assert [x["id"] for x in a["entrees"]] == [48] and a["entrees"][0]["volume"] == 75
faux("wpctl", 'exit 0'); vider(); s.audio_defaut(47); assert "set-default 47" in appels()
try: s.audio_defaut("47; reboot"); raise SystemExit("identifiant invalide accepté")
except ValueError: pass
# Outil absent : erreur claire, pas de plantage
os.environ["PATH"] = "/nonexistent"; vider()
try: s.wifi_liste(); raise SystemExit("outil absent ignoré")
except s.ErreurSysteme as e: assert "pas installé" in str(e)
print("Système : OK")

# ---- Écrans
os.environ["PATH"] = f"{bin_}:/usr/bin:/bin"
SORTIE = '''eDP-1 "Panneau interne (eDP-1)"
  Make: X
  Enabled: yes
  Modes:
    1920x1080 px, 60.000999 Hz
    2560x1600 px, 60.000000 Hz (preferred, current)
    2560x1600 px, 120.000000 Hz
  Position: 0,0
  Transform: normal
  Scale: 1.500000
HDMI-A-1 "Moniteur (HDMI-A-1)"
  Enabled: yes
  Modes:
    1920x1080 px, 60.000000 Hz (preferred, current)
  Position: 1707,0
  Transform: 90
  Scale: 1.000000
'''
e = s.analyser_ecrans(SORTIE)
assert [x["nom"] for x in e] == ["eDP-1", "HDMI-A-1"] and e[0]["echelle"] == 1.5 and e[1]["transform"] == "90" and e[1]["position"] == (1707, 0)
assert s.texte_mode(s.mode_courant(e[0])) == "2560×1600 à 60 Hz" and len(e[0]["modes"]) == 3
assert s.reglage_actuel(e[0])["mode"] == "2560x1600@60.000"
assert s.taille_logique(e[0]) == (1707, 1067) and s.taille_logique(e[1]) == (1080, 1920)   # échelle puis rotation
assert s.position_relative((1707, 1067), (0, 0), (1080, 1920), "droite") == (1707, 0)
assert s.position_relative((1707, 1067), (0, 0), (1080, 1920), "gauche") == (-1080, 0)
assert s.position_relative((1707, 1067), (0, 0), (1080, 1920), "dessus") == (0, -1920)
assert s.position_relative((1707, 1067), (0, 0), (1080, 1920), "dessous") == (0, 1067)
assert s.arguments_ecrans({"eDP-1": dict(mode="2560x1600@120.000", echelle=2, transform="270", position=[0, 0])}, e) == \
    ["--output", "eDP-1", "--on", "--mode", "2560x1600@120.000Hz", "--scale", "2.00", "--transform", "270", "--pos", "0,0"]
assert s.arguments_ecrans({"HDMI-A-1": dict(actif=False)}, e) == ["--output", "HDMI-A-1", "--off"]
for mauvais, message in (({"eDP-1; reboot": {}}, "inconnu"), ({"VGA-1": {}}, "inconnu"), ({"eDP-1": dict(mode="1x1@60.000")}, "pris en charge"),
                         ({"eDP-1": dict(mode="oups")}, "pris en charge"), ({"eDP-1": dict(echelle=9)}, "Échelle"),
                         ({"eDP-1": dict(transform="45")}, "Rotation"), ({"eDP-1": dict(position=[10 ** 9, 0])}, "limites"),
                         ({"eDP-1": dict(actif=False), "HDMI-A-1": dict(actif=False)}, "dernier")):
    try: s.arguments_ecrans(mauvais, e); raise SystemExit(f"accepté : {mauvais}")
    except s.ErreurSysteme as err: assert message in str(err), (mauvais, str(err))
faux("wlr-randr", f"if [ $# -eq 0 ]; then cat <<'X'\n{SORTIE}X\nfi")
vider(); s.ecrans_appliquer({"eDP-1": dict(echelle=2)}); assert "wlr-randr --output eDP-1 --on --scale 2.00" in appels()

# ---- Réseau avancé
U1, U2 = "11111111-2222-3333-4444-555555555555", "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
assert s.analyser_connexions(f"Maison:{U1}:802-11-wireless:wlan0\nMon VPN:{U2}:wireguard:\nmauvaise:pas-un-uuid:x:y\nCafé\\: bis:{U1}:802-3-ethernet:") == [
    dict(nom="Maison", uuid=U1, type="wifi", appareil="wlan0", active=True), dict(nom="Mon VPN", uuid=U2, type="wireguard", appareil="", active=False),
    dict(nom="Café: bis", uuid=U1, type="câble", appareil="", active=False)]
faux("nmcli", r'''case "$*" in
 *"-g ipv4.method"*) printf 'manual\n192.168.1.20/24\n192.168.1.1\n1.1.1.1,8.8.8.8\n';;
 *"connection modify"*|*"connection up"*|*"connection down"*|*"connection delete"*|*"connection import"*) ;;
 *"hidden yes"*) read mdp; [ "$mdp" = "bonmdp" ] || exit 4;;
esac''')
assert s.ip_lire(U1) == dict(methode="manual", adresse="192.168.1.20/24", passerelle="192.168.1.1", dns=["1.1.1.1", "8.8.8.8"])
vider(); s.ip_definir(U1, "manual", "192.168.1.20/24", "192.168.1.1", ["1.1.1.1", "8.8.8.8"])
assert "ipv4.method manual ipv4.addresses 192.168.1.20/24 ipv4.gateway 192.168.1.1 ipv4.dns 1.1.1.1 8.8.8.8" in appels() and f"connection up {U1}" in appels()
vider(); s.ip_definir(U1, "auto"); assert "ipv4.method auto ipv4.addresses" in appels()
for args in (("manual", "192.168.1.20", "192.168.1.1", []), ("manual", "pas une ip/24", "", []), ("manual", "192.168.1.20/24", "10.0.0.1", []),
             ("manual", "192.168.1.20/24", "192.168.1.1", ["1.1.1.1; reboot"]), ("manual", "192.168.1.20/24;x", "", []), ("bizarre", "", "", [])):
    try: s.ip_definir(U1, *args); raise SystemExit(f"IP acceptée : {args}")
    except s.ErreurSysteme: pass
for mauvais in ("", "-h", "pas-un-uuid", U1 + "; rm"):
    try: s.connexion_agir("supprimer", mauvais); raise SystemExit(f"uuid accepté : {mauvais!r}")
    except s.ErreurSysteme: pass
vider(); s.connexion_agir("supprimer", U2); assert f"connection delete uuid {U2}" in appels()
dossier = Path(tempfile.mkdtemp()); (dossier / "vpn.conf").write_text("[Interface]"); (dossier / "x.ovpn").write_text("client"); (dossier / "nope.txt").write_text("x")
vider(); s.vpn_importer(dossier / "vpn.conf"); s.vpn_importer(dossier / "x.ovpn")
assert "import type wireguard file" in appels() and "import type openvpn file" in appels()
for mauvais in (dossier / "nope.txt", dossier / "absent.conf"):
    try: s.vpn_importer(mauvais); raise SystemExit(f"import accepté : {mauvais}")
    except s.ErreurSysteme: pass
vider(); s.wifi_masque_connecter("Caché", "bonmdp"); assert "bonmdp" not in appels() and "hidden yes" in appels()
try: s.wifi_masque_connecter("Caché", "faux"); raise SystemExit("mauvais mot de passe accepté")
except s.ErreurSysteme: pass
print("Système (écrans, réseau avancé) : OK")

# ---- Luminosité et batterie (faux /sys et faux busctl)
sys_ = Path(tempfile.mkdtemp())
(sys_ / "backlight/intel_backlight").mkdir(parents=True); (sys_ / "backlight/intel_backlight/brightness").write_text("480\n"); (sys_ / "backlight/intel_backlight/max_brightness").write_text("960\n")
assert s.luminosite_lire(sys_ / "backlight") == dict(nom="intel_backlight", valeur=480, maximum=960, pourcent=50)
assert s.luminosite_lire(sys_ / "absent") is None
(vide := sys_ / "vide").mkdir(); assert s.luminosite_lire(vide) is None
(sys_ / "backlight/aaa_casse").mkdir(); (sys_ / "backlight/aaa_casse/brightness").write_text("x")      # trié avant le bon, mais illisible
assert s.luminosite_lire(sys_ / "backlight")["nom"] == "intel_backlight"
faux("busctl", "exit 0"); vider()
assert s.luminosite_definir(75, sys_ / "backlight") == 75
assert "SetBrightness ssu backlight intel_backlight 720" in appels(), appels()
assert s.luminosite_definir(0, sys_ / "backlight") == 5 and "intel_backlight 48" in appels()          # plancher à 5 %
assert s.luminosite_definir(500, sys_ / "backlight") == 100 and "intel_backlight 960" in appels()
for mauvais in ("50", None, True, [1]):
    try: s.luminosite_definir(mauvais, sys_ / "backlight"); raise SystemExit(f"luminosité acceptée : {mauvais!r}")
    except s.ErreurSysteme: pass
try: s.luminosite_definir(50, sys_ / "absent"); raise SystemExit("écran sans réglage accepté")
except s.ErreurSysteme: pass
faux("busctl", 'echo "Access denied" >&2; exit 1')
try: s.luminosite_definir(50, sys_ / "backlight"); raise SystemExit("refus de logind ignoré")
except s.ErreurSysteme as e: assert "Access denied" in str(e)

def alim(**blocs):
    racine = Path(tempfile.mkdtemp())
    for nom, champs in blocs.items():
        (racine / nom).mkdir()
        for k, v in champs.items(): (racine / nom / k).write_text(str(v))
    return racine
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=72, status="Discharging", scope="System"), AC=dict(type="Mains", online=0))) == dict(pourcent=72, etat="decharge", secteur=False)
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=40, status="Charging"), AC=dict(type="Mains", online=1))) == dict(pourcent=40, etat="charge", secteur=True)
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=100, status="Full")))["etat"] == "pleine"
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=80, status="Not charging")))["etat"] == "pleine"
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=60, status="Discharging"), BAT1=dict(type="Battery", capacity=20, status="Discharging")))["pourcent"] == 40
assert s.batterie_lire(alim(souris=dict(type="Battery", capacity=3, status="Discharging", scope="Device"))) is None   # une souris n'est pas l'ordinateur
assert s.batterie_lire(alim(AC=dict(type="Mains", online=1))) is None and s.batterie_lire(sys_ / "absent") is None
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity=500, status="Discharging")))["pourcent"] == 100        # valeur absurde bornée
assert s.batterie_lire(alim(BAT0=dict(type="Battery", capacity="abc", status="Discharging"))) is None

B = lambda p, e="decharge": dict(pourcent=p, etat=e, secteur=False)
assert s.niveau_alerte(B(50), None) == (None, None)
assert s.niveau_alerte(B(15), None) == (15, 15) and s.niveau_alerte(B(14), 15) == (None, 15)        # une seule alerte par seuil
assert s.niveau_alerte(B(5), 15) == (5, 5) and s.niveau_alerte(B(3), 5) == (None, 5)
assert s.niveau_alerte(B(4), None) == (5, 5)                                                       # démarré déjà très bas : alerte critique directe
assert s.niveau_alerte(B(10, "charge"), 5) == (None, None)                                         # en charge : on repart de zéro
assert s.niveau_alerte(B(30), 5) == (None, None) and s.niveau_alerte(B(14), None) == (15, 15)      # remontée puis nouvelle décharge : on prévient à nouveau
assert s.niveau_alerte(None, 5) == (None, None)
print("Système (luminosité, batterie) : OK")
