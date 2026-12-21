#!/usr/bin/python3
"""Teste les pages Réseau, Bluetooth, Imprimantes, Disques et Son des Paramètres avec de faux outils.
Lancer : xvfb-run -a python3 tests/test-parametres-systeme.py"""
import importlib.machinery, importlib.util, os, sys, tempfile, time
from pathlib import Path

racine = Path(__file__).resolve().parent.parent
bin_, journal = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()) / "journal"
def faux(nom, corps):
    p = bin_ / nom; p.write_text("#!/bin/sh\necho \"$0 $*\" >> '%s'\n%s\n" % (journal, corps)); p.chmod(0o755)
faux("nmcli", r'''case "$*" in
 "radio wifi") echo enabled;;
 *"TYPE,STATE,CONNECTION"*) echo "ethernet:connected:Filaire";;
 *"NAME,TYPE"*) printf 'Maison:802-11-wireless\n';;
 *"NAME,UUID,TYPE,DEVICE"*) printf 'Maison:11111111-2222-3333-4444-555555555555:802-11-wireless:wlan0\nMon VPN:aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee:wireguard:\nlo:bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee:loopback:lo\n';;
 *"-g ipv4.method"*) printf 'manual\n192.168.1.20/24\n192.168.1.1\n1.1.1.1\n';;
 *"connection modify"*|*"connection up"*|*"connection down"*|*"connection delete"*|*"connection import"*) ;;
 *"dev wifi list"*) printf '*:Maison:70:WPA2\n:Voisin:55:WPA2\n:Cafe:40:--\n';;
 *"wifi connect"*) read mdp; [ "$mdp" = "bonmdp" ] || exit 4;;
esac''')
faux("bluetoothctl", r'''case "$1" in
 show) echo "Powered: yes";;
 devices) printf 'Device AA:BB:CC:DD:EE:01 Souris\nDevice AA:BB:CC:DD:EE:02 Casque\n';;
 info) if [ "$2" = "AA:BB:CC:DD:EE:02" ]; then printf 'Paired: yes\nConnected: yes\n'; else printf 'Paired: no\nConnected: no\n'; fi;;
esac''')
faux("lpstat", 'echo "printer Brother is idle.  enabled since x"; echo "printer HP is idle.  enabled since x"; echo "system default destination: Brother"')
faux("lpadmin", "exit 0")
faux("lsblk", '''cat <<'JSON'
{"blockdevices":[{"name":"sda","path":"/dev/sda","size":"500000000000","type":"disk","rm":false,"model":"SSD","children":[
 {"name":"sda2","path":"/dev/sda2","size":"499000000000","type":"part","fstype":"ext4","label":"Pontis","mountpoints":["/"],"fsused":"1000"}]},
 {"name":"sdb","path":"/dev/sdb","size":"32000000000","type":"disk","rm":true,"model":"USB","children":[
 {"name":"sdb1","path":"/dev/sdb1","size":"31000000000","type":"part","fstype":"exfat","label":"CLE","mountpoints":["/run/media/u/CLE"],"fsused":"5000"}]}]}
JSON''')
faux("udisksctl", "exit 0")
faux("wlr-randr", r'''if [ $# -eq 0 ]; then cat <<'X'
eDP-1 "Panneau (eDP-1)"
  Enabled: yes
  Modes:
    1920x1080 px, 60.000000 Hz
    2560x1600 px, 60.000000 Hz (preferred, current)
    2560x1600 px, 120.000000 Hz
  Position: 0,0
  Transform: normal
  Scale: 1.000000
HDMI-A-1 "Moniteur (HDMI-A-1)"
  Enabled: yes
  Modes:
    1920x1080 px, 60.000000 Hz (preferred, current)
  Position: 2560,0
  Transform: normal
  Scale: 1.000000
X
fi''')
faux("wpctl", r'''if [ "$1" = status ]; then cat <<'S'
Audio
 ├─ Sinks:
 │  *   46. Haut-parleurs                 [vol: 0.40]
 │      47. HDMI                          [vol: 1.00]
 ├─ Sources:
 │  *   48. Micro interne                 [vol: 0.75]
S
fi''')
os.environ["PATH"] = f"{bin_}:/usr/bin:/bin"
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()

faux("busctl", "exit 0")
chemin = racine / "config/includes.chroot/usr/local/bin/pontis-parametres"
spec = importlib.util.spec_from_loader("p", importlib.machinery.SourceFileLoader("p", str(chemin)))
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
Gtk, Parametres = p.interface()
from gi.repository import Gio
# Faux écran interne (rétroéclairage) et fausse batterie
fausse_racine = Path(tempfile.mkdtemp()) / "backlight"; (fausse_racine / "panel").mkdir(parents=True)
(fausse_racine / "panel/brightness").write_text("300"); (fausse_racine / "panel/max_brightness").write_text("1000")
_lire, _definir = p.systeme.luminosite_lire, p.systeme.luminosite_definir
p.systeme.luminosite_lire = lambda racine=None: _lire(racine or fausse_racine); p.systeme.luminosite_definir = lambda v, racine=None: _definir(v, racine or fausse_racine)
p.systeme.batterie_lire = lambda: dict(pourcent=42, etat="decharge", secteur=False)
def appels(): return journal.read_text() if journal.exists() else ""
def attendre(condition, delai=8):
    fin = time.time() + delai
    while time.time() < fin:
        while Gtk.events_pending(): Gtk.main_iteration()
        if condition(): return
        time.sleep(0.02)
    raise SystemExit("délai dépassé : " + (appels()[-300:] or "aucun appel"))
def titres(boite):
    return [l.get_children()[0].get_children()[0].get_text() for l in boite.get_children()]
def bouton(boite, rang, nom):
    return next(b for b in boite.get_children()[rang].get_children() if isinstance(b, Gtk.Button) and b.get_label() == nom)

app = Gtk.Application(application_id="org.pontis.TestParametresSysteme", flags=Gio.ApplicationFlags.NON_UNIQUE)
fen = Parametres(app, "reseau")

# Réseau : liste triée, l'actif d'abord, interrupteur à jour, aucune commande d'activation déclenchée par l'affichage
attendre(lambda: len(fen.boite_wifi.get_children()) == 3)
assert titres(fen.boite_wifi) == ["Maison", "Voisin", "Cafe"] and fen.wifi_interrupteur.get_active()
assert "radio wifi on" not in appels() and "radio wifi off" not in appels(), appels()
assert [b.get_label() for b in fen.boite_wifi.get_children()[0].get_children() if isinstance(b, Gtk.Button)] != []
fen.demander = lambda *a, **k: "bonmdp"
fen.connecter(dict(ssid="Voisin", securise=True), False)
attendre(lambda: "wifi connect Voisin" in appels() or "wifi connect" in appels())
assert "bonmdp" not in appels()                       # jamais en argument
fen.demander = lambda *a, **k: None; n = appels().count("wifi connect")
fen.connecter(dict(ssid="Voisin", securise=True), False); time.sleep(.3)
assert appels().count("wifi connect") == n            # mot de passe refusé par l'utilisateur : aucune connexion
fen.wifi_interrupteur.set_active(False)               # l'utilisateur coupe le Wi-Fi
attendre(lambda: "radio wifi off" in appels())

# Bluetooth : connecté d'abord, bouton adapté à l'état
fen.pile.set_visible_child_name("bluetooth")
attendre(lambda: len(fen.boite_bt.get_children()) == 2)
assert titres(fen.boite_bt) == ["Casque", "Souris"]
assert bouton(fen.boite_bt, 0, "Déconnecter") and bouton(fen.boite_bt, 1, "Associer")
bouton(fen.boite_bt, 1, "Associer").clicked()
attendre(lambda: "pair AA:BB:CC:DD:EE:01" in appels())
assert "radio wifi on" not in appels() and "power off" not in appels() and "power on" not in appels()

# Imprimantes
attendre(lambda: len(fen.boite_imp.get_children()) == 2)
assert titres(fen.boite_imp) == ["Brother", "HP"] and not bouton(fen.boite_imp, 0, "Par défaut").get_sensitive()
bouton(fen.boite_imp, 1, "Par défaut").clicked(); attendre(lambda: "lpadmin -d HP" in appels())

# Disques : la partition système n'a aucun bouton, la clé USB peut être démontée, le disque amovible pas encore éjecté
attendre(lambda: len(fen.boite_dq.get_children()) == 4)
lignes = fen.boite_dq.get_children()
assert not [b for b in lignes[1].get_children() if isinstance(b, Gtk.Button)]
bouton(fen.boite_dq, 3, "Démonter").clicked(); attendre(lambda: "unmount -b /dev/sdb1" in appels())
assert not bouton(fen.boite_dq, 2, "Éjecter").get_sensitive()

# Son : périphériques et volumes
attendre(lambda: len(fen.boite_son.get_children()) >= 8)
combos = [w for w in fen.boite_son.get_children() if isinstance(w, Gtk.ComboBoxText)]
assert len(combos) == 2 and combos[0].get_active_id() == "46" and combos[1].get_active_id() == "48"
combos[0].set_active_id("47"); attendre(lambda: "set-default 47" in appels())

# Écran : deux cartes, réglage appliqué puis annulé faute de confirmation, puis confirmé et enregistré
fen.pile.set_visible_child_name("ecran")
attendre(lambda: len(getattr(fen, "cartes", {})) == 2)
c = fen.cartes["eDP-1"]
assert c["resolution"].get_active_id() == "2560x1600" and c["frequence"].get_active_id() == "60.000" and c["placement"] is not None
assert fen.cartes["HDMI-A-1"]["placement"] is not None
c["frequence"].set_active_id("120.000"); c["echelle"].set_active_id("2.00"); c["rotation"].set_active_id("270")
c["placement"].set_active_id("droite|HDMI-A-1")
n = appels().count("wlr-randr --output")
fen.confirmer_ecran = lambda: False
next(b for b in fen.boite_ecran.get_children()[0].get_children() if isinstance(b, Gtk.Button)).clicked()
attendre(lambda: appels().count("wlr-randr --output") >= n + 2)       # réglage puis retour en arrière
appliques = [l for l in appels().splitlines() if "wlr-randr --output" in l]
assert "--mode 2560x1600@120.000Hz --scale 2.00 --transform 270 --pos 4480,0" in appliques[-2], appliques[-2]
assert "--scale 1.00 --transform normal" in appliques[-1], appliques[-1]
assert not (Path(os.environ["XDG_CONFIG_HOME"]) / "pontis/ecrans.json").exists()
attendre(lambda: len(getattr(fen, "cartes", {})) == 2)
c = fen.cartes["eDP-1"]; c["echelle"].set_active_id("1.50")
fen.confirmer_ecran = lambda: True
next(b for b in fen.boite_ecran.get_children()[0].get_children() if isinstance(b, Gtk.Button)).clicked()
import json
fichier = Path(os.environ["XDG_CONFIG_HOME"]) / "pontis/ecrans.json"
attendre(lambda: fichier.exists())
assert json.loads(fichier.read_text())["eDP-1"]["echelle"] == 1.5
p.appliquer()                                                           # au démarrage de la session : réapplique le réglage enregistré
assert "--scale 1.50" in appels().splitlines()[-1]

# Réseau avancé : la boucle locale est cachée ; actions sur la connexion et sur le VPN
fen.pile.set_visible_child_name("reseau_avance")
attendre(lambda: len(fen.boite_av.get_children()) == 2)
assert titres(fen.boite_av) == ["Maison", "Mon VPN"]
assert not [b for b in fen.boite_av.get_children()[1].get_children() if isinstance(b, Gtk.Button) and b.get_label() == "Adresse IP…"]
bouton(fen.boite_av, 1, "Activer").clicked(); attendre(lambda: "connection up uuid aaaaaaaa" in appels())
bouton(fen.boite_av, 0, "Désactiver").clicked(); attendre(lambda: "connection down uuid 11111111" in appels())
bouton(fen.boite_av, 1, "Supprimer").clicked(); attendre(lambda: "connection delete uuid aaaaaaaa" in appels())
Gtk.Dialog.run = lambda self: Gtk.ResponseType.OK                       # la fenêtre d'adresse IP est acceptée telle quelle
bouton(fen.boite_av, 0, "Adresse IP…").clicked()
attendre(lambda: "ipv4.method manual ipv4.addresses 192.168.1.20/24 ipv4.gateway 192.168.1.1 ipv4.dns 1.1.1.1" in appels())

# Luminosité : le curseur reflète l'écran, et un déplacement applique la valeur (après le délai de calme)
fen.pile.set_visible_child_name("ecran")
assert fen.curseur_lum.get_value() == 30
fen.curseur_lum.set_value(70); fen.curseur_lum.set_value(72); fen.curseur_lum.set_value(75)       # plusieurs mouvements d'affilée
attendre(lambda: "SetBrightness ssu backlight panel 750" in appels())
assert appels().count("SetBrightness") == 1, "un seul réglage attendu après le glissement"
# Batterie : affichée dans « Veille et énergie »
fen.pile.set_visible_child_name("energie")
def textes(w):
    return [w.get_text()] if isinstance(w, Gtk.Label) else [t for c in (w.get_children() if hasattr(w, "get_children") else []) for t in textes(c)]
assert any("Batterie : 42 % (sur batterie)" in t for t in textes(fen.pile.get_child_by_name("energie")))
print("Paramètres (système) : OK")
