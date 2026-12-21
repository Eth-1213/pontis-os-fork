#!/usr/bin/python3
"""Teste les notifications Pontis sur un vrai bus de session.
Lancer : dbus-run-session -- xvfb-run -a python3 tests/test-notifications.py"""
import importlib.machinery, importlib.util, os, subprocess, tempfile, time
from pathlib import Path

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-notifications"
spec = importlib.util.spec_from_loader("n", importlib.machinery.SourceFileLoader("n", str(chemin)))
n = importlib.util.module_from_spec(spec); spec.loader.exec_module(n)

# ---- Balisage : seules b, i, u survivent, bien fermées ; rien d'exécutable ni de lien
assert n.nettoyer_balisage("Salut <b>toi</b> & <i>moi</i>") == "Salut <b>toi</b> &amp; <i>moi</i>"
assert n.nettoyer_balisage("<b>ouvert") == "<b>ouvert</b>" and n.nettoyer_balisage("fermé</b>") == "fermé"
assert n.nettoyer_balisage("<b><i>x</b>") == "<b><i>x</i></b>"                      # fermeture croisée réparée
assert n.nettoyer_balisage('<a href="http://x">lien</a> <img src="x"> <span foreground="red">rouge</span>') == "lien  rouge"
assert n.nettoyer_balisage("AT&T 5 < 6 &lt;b&gt;") == "AT&amp;T 5 &lt; 6 &lt;b&gt;"  # texte littéral jamais interprété comme balise
assert n.nettoyer_balisage("<b onclick='x'>t</b>") == "t"                            # attributs : balise rejetée
assert n.nettoyer_texte("a\x00b\x1b[31mc\nd", 100) == "ab[31mc\nd" and len(n.nettoyer_texte("x" * 5000, 1000)) == 1000
assert n.icone_utilisable("dialog-information") == ("nom", "dialog-information") and n.icone_utilisable("../../etc/passwd") is None
assert n.icone_utilisable("") is None and n.icone_utilisable("/nonexistent.png") is None and n.icone_utilisable("a b; rm") is None
png = Path(tempfile.mkdtemp()) / "i.png"; png.write_bytes(b"x"); assert n.icone_utilisable(f"file://{png}") == ("fichier", str(png))
lien = png.parent / "lien.png"; lien.symlink_to("/etc/passwd"); assert n.icone_utilisable(str(lien)) is None   # pas de lien symbolique

# ---- Pile
p = n.Pile(max_total=3, max_visibles=2)
a, _ = p.notifier("app", 0, "", "un", "", [], {}, -1); b, _ = p.notifier("app", 0, "", "deux", "", [], {}, 0)
assert (a.id, b.id) == (1, 2) and a.delai_ms == n.DELAI_DEFAUT and b.delai_ms is None      # -1 → défaut, 0 → permanent
c, _ = p.notifier("app", 1, "", "un bis", "", [], {}, 1000); assert c.id == 1 and [x.resume for x in p.liste] == ["un bis", "deux"]
crit, _ = p.notifier("app", 0, "", "alerte", "", [], {"urgency": 2}, -1); assert crit.delai_ms is None and crit.urgence == 2
assert p.notifier("app", 0, "", "x", "", [], {"urgency": "oups"}, -1)[0].urgence == 1       # indice invalide ignoré
_, retirees = p.notifier("app", 0, "", "plein", "", [], {}, -1); assert retirees and retirees[0][1] == n.INDEFINIE and len(p.liste) == 3
assert len(p.visibles()) == 2 and not p.fermer(999) and p.fermer(p.liste[0].id)
act, _ = n.Pile().notifier("app", 0, "", "r", "", ["default", "Ouvrir", "mauvaise cle!", "x", "ok", "OK", "a", "A", "b", "B", "c", "C", "impair"], {}, -1)
assert act.actions == [("default", "Ouvrir"), ("ok", "OK"), ("a", "A"), ("b", "B")]        # clés invalides ignorées, 4 au plus

q = n.Pile(); a1, _ = q.notifier("l", 0, "", "Luminosité", "40 %", [], {"synchronous": "luminosite"}, 1500)
a2, _ = q.notifier("l", 0, "", "Luminosité", "45 %", [], {"synchronous": "luminosite"}, 1500)
assert a1.id == a2.id and len(q.liste) == 1 and q.liste[0].corps == "45 %"                  # même clé : remplacée
a3, _ = q.notifier("l", 0, "", "Autre", "x", [], {"synchronous": "volume"}, 1500); assert a3.id != a1.id and len(q.liste) == 2
a4, _ = q.notifier("l", 0, "", "x", "y", [], {"synchronous": "mauvaise clé; rm"}, 1500); assert a4.cle == "" and len(q.liste) == 3
a5, _ = q.notifier("l", 0, "", "x", "y", [], {"synchronous": 42}, 1500); assert a5.cle == ""

# ---- Service sur un vrai bus
GLib, Gio, Service = n.interface()
import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk
def pomper(condition=lambda: False, delai=6):
    fin = time.time() + delai
    while time.time() < fin and not condition():
        while GLib.MainContext.default().iteration(False): pass
        while Gtk.events_pending(): Gtk.main_iteration()
        time.sleep(0.01)
    return condition()
service = Service(); assert pomper(lambda: service.pret), "le service n'a pas pris le nom sur le bus"
signaux = []
client = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_LOAD_PROPERTIES | Gio.DBusProxyFlags.DO_NOT_AUTO_START,
                                        None, n.NOM_BUS, n.CHEMIN, n.NOM_BUS, None)
client.connect("g-signal", lambda _p, _s, nom, params: signaux.append((nom, params.unpack())))
def appeler(methode, params=None):
    resultat = []
    client.call(methode, params, Gio.DBusCallFlags.NONE, 5000, None, lambda c, r: resultat.append(c.call_finish(r)))
    assert pomper(lambda: resultat), f"pas de réponse à {methode}"
    return resultat[0].unpack()
def notifier(resume, corps="", actions=(), hints=None, delai=-1, remplace=0, icone="", appli="test"):
    return appeler("Notify", GLib.Variant("(susssasa{sv}i)", (appli, remplace, icone, resume, corps, list(actions), hints or {}, delai)))[0]

assert appeler("GetServerInformation") == ("Pontis Notifications", "Pontis", "1.0", "1.2")
assert "body-markup" in appeler("GetCapabilities")[0] and "actions" in appeler("GetCapabilities")[0]
assert notifier("Premier", "Corps <b>gras</b>") == 1 and notifier("Deuxième") == 2
assert service.fenetre.get_visible() and len(service.colonne.get_children()) == 2
assert notifier("Premier bis", remplace=1) == 1 and len(service.colonne.get_children()) == 2        # remplacement : même identifiant

appeler("CloseNotification", GLib.Variant("(u)", (2,)))
assert pomper(lambda: ("NotificationClosed", (2, 3)) in signaux) and len(service.colonne.get_children()) == 1
appeler("CloseNotification", GLib.Variant("(u)", (999,)))                                          # identifiant inconnu : pas d'erreur

# Expiration
signaux.clear(); court = notifier("Éphémère", delai=300)
assert pomper(lambda: ("NotificationClosed", (court, 1)) in signaux), signaux

# Action : le bouton émet ActionInvoked puis ferme
signaux.clear(); ident = notifier("Question", actions=["default", "Ouvrir", "oui", "Oui"], delai=0)
carte = service.colonne.get_children()[0]
def boutons(w):
    return [w] if isinstance(w, Gtk.Button) else [b for c in (w.get_children() if hasattr(w, "get_children") else []) for b in boutons(c)]
oui = next(b for b in boutons(carte) if b.get_label() == "Oui"); oui.clicked()
assert pomper(lambda: ("ActionInvoked", (ident, "oui")) in signaux and ("NotificationClosed", (ident, 2)) in signaux), signaux

# Ne pas déranger : un message normal est écarté, une alerte critique s'affiche
n.regler_silence(True); signaux.clear(); avant = len(service.colonne.get_children())
muet = notifier("Silencieux"); assert pomper(lambda: ("NotificationClosed", (muet, 4)) in signaux) and len(service.colonne.get_children()) == avant
critique = notifier("Urgent", hints={"urgency": GLib.Variant("y", 2)}); assert len(service.colonne.get_children()) == avant + 1
n.regler_silence(False); assert not n.silence_actif()
appeler("CloseNotification", GLib.Variant("(u)", (critique,)))

# Le vrai notify-send, client standard du bureau
signaux.clear(); avant = len(service.colonne.get_children())
proc = subprocess.Popen(["notify-send", "-a", "Essai", "-t", "0", "Titre libnotify", "Corps <b>ok</b>"])
assert pomper(lambda: proc.poll() is not None) and proc.returncode == 0 and len(service.colonne.get_children()) == avant + 1

# Inondation : plafond respecté, l'interface n'affiche jamais plus de 5 cartes
for i in range(60): notifier(f"Spam {i}", delai=0)
assert len(service.pile.liste) <= n.MAX_TOTAL and len(service.colonne.get_children()) == n.MAX_VISIBLES
# Entrées hostiles : texte énorme, balisage piégé, indices bizarres, icône hors-sol — le service reste vivant
notifier("x" * 100000, "<script>alert(1)</script><b>" * 1000, hints={"urgency": GLib.Variant("s", "oups"), "image-path": GLib.Variant("s", "/etc/shadow")}, icone="../../etc/passwd")
assert appeler("GetServerInformation")[0] == "Pontis Notifications"
for dossier in (Path(os.environ["XDG_CONFIG_HOME"]),): assert not (dossier / "pontis/ne-pas-deranger").exists()
# Ligne de commande du silence
env = {**os.environ}; assert subprocess.run([str(chemin), "--silence", "on"], env=env).returncode == 0
assert subprocess.run([str(chemin), "--silence", "etat"], env=env, capture_output=True, text=True).stdout.strip() == "on"
subprocess.run([str(chemin), "--silence", "off"], env=env); assert subprocess.run([str(chemin), "--silence", "bizarre"], env=env).returncode == 2
print("Notifications : OK")
