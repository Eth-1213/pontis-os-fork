"""Test réel de pontis-polkit contre un vrai polkitd (lancé par tests/test-polkit-reel.sh, en tant qu'utilisateur de test)."""
import importlib.machinery, importlib.util, subprocess, sys
chemin, motdepasse, mode = sys.argv[1], sys.argv[2], sys.argv[3]
l = importlib.machinery.SourceFileLoader("pk", chemin); s = importlib.util.spec_from_loader("pk", l)
pk = importlib.util.module_from_spec(s); l.exec_module(pk)
Agent, Gio, GLib, Polkit, Gtk = pk.interface()
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None); agent = Agent(bus)
bus.call_sync("org.freedesktop.PolicyKit1", "/org/freedesktop/PolicyKit1/Authority", "org.freedesktop.PolicyKit1.Authority",
              "RegisterAuthenticationAgent", pk.args_enregistrement(GLib, "fr_FR.UTF-8"), None, Gio.DBusCallFlags.NONE, -1, None)
# 1) un autre programme que polkitd ne doit pas pouvoir faire afficher une demande
autre = Gio.DBusConnection.new_for_address_sync(Gio.dbus_address_get_for_bus_sync(Gio.BusType.SYSTEM, None),
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
refuse = {}
def usurper():
    def fini(c, res):
        try:
            c.call_finish(res); refuse["ok"] = False
        except GLib.Error as e:
            refuse["ok"] = "AccessDenied" in str(e)
    autre.call(bus.get_unique_name(), pk.CHEMIN_AGENT, "org.freedesktop.PolicyKit1.AuthenticationAgent", "BeginAuthentication",
               GLib.Variant("(sssa{ss}sa(sa{sv}))", ("x", "Faux", "", {}, "c", [("unix-user", {"uid": GLib.Variant("u", 0)})])),
               None, Gio.DBusCallFlags.NONE, 3000, None, fini)
    return False
GLib.timeout_add(100, usurper)
resultat = {}
proc = subprocess.Popen(["pkexec", "/bin/true"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
def tenter():
    if proc.poll() is not None:
        resultat["code"] = proc.returncode; Gtk.main_quit(); return False
    for w in Gtk.Window.list_toplevels():
        if hasattr(w, "champ"):
            if w.champ.get_sensitive() and w.ok.get_sensitive() and not resultat.get("envoye"):
                w.champ.set_text(motdepasse); w.envoyer(); resultat["envoye"] = True
            elif resultat.get("envoye") and w.champ.get_sensitive() and "incorrect" in w.etat.get_label():
                resultat["vu_erreur"] = True; w.rappel("annuler", None)
    return True
GLib.timeout_add(200, tenter); GLib.timeout_add(20000, lambda: (resultat.setdefault("code", "delai"), Gtk.main_quit()))
Gtk.main()
print(mode == "bon" and resultat.get("code") == 0 and refuse.get("ok") and "OK polkit réel : bon mot de passe accepté, usurpation refusée"
      or mode != "bon" and resultat.get("code") == 126 and resultat.get("vu_erreur") and "OK polkit réel : mauvais mot de passe refusé puis annulé"
      or f"ÉCHEC {resultat} {refuse}")
