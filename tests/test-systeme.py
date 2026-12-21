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
