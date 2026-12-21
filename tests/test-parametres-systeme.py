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

chemin = racine / "config/includes.chroot/usr/local/bin/pontis-parametres"
spec = importlib.util.spec_from_loader("p", importlib.machinery.SourceFileLoader("p", str(chemin)))
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
Gtk, Parametres = p.interface()
from gi.repository import Gio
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
print("Paramètres (système) : OK")
