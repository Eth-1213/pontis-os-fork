import importlib.machinery, importlib.util, os, sys
from pathlib import Path
rac = Path(__file__).resolve().parent.parent
l = importlib.machinery.SourceFileLoader("pk", str(rac / "config/includes.chroot/usr/local/bin/pontis-polkit"))
s = importlib.util.spec_from_loader("pk", l); pk = importlib.util.module_from_spec(s); l.exec_module(pk)

assert pk.nettoyer_invite("Password: ") == "Mot de passe" and pk.nettoyer_invite("") == "Mot de passe"
assert pk.nettoyer_invite("Code PIN :") == "Code PIN"
assert pk.choisir_uid([5, 1000], 1000) == 1000 and pk.choisir_uid([5, 7], 1000) == 5 and pk.choisir_uid([], 1) is None
assert pk.noms_utilisateurs([0, 999999]) == [(0, "root")]

class Faux:
    def __init__(self, ident, ck):
        self.ident, self.ck, self.h, self.reps, self.annule, self.init = ident, ck, {}, [], False, False
    def connect(self, n, f): self.h[n] = f
    def initiate(self): self.init = True
    def response(self, r): self.reps.append(r)
    def cancel(self): self.annule = True

class Vue:
    def __init__(self): self.ev = []
    def demander(self, t, e): self.ev.append(("q", t, e))
    def afficher_erreur(self, t): self.ev.append(("err", t))
    def afficher_info(self, t): self.ev.append(("info", t))

def cas():
    sessions, fins, vue = [], [], Vue()
    def fab(i, c): f = Faux(i, c); sessions.append(f); return f
    d = pk.Demande(fab, ["moi"], "COOKIE", vue, fins.append)
    return d, sessions, fins, vue

# succès
d, ss, fins, vue = cas(); d.demarrer()
assert ss[0].init and ss[0].ck == "COOKIE" and ss[0].ident == "moi"
ss[0].h["request"](ss[0], "Password: ", False)
assert vue.ev[-1] == ("q", "Mot de passe", False)
d.repondre("secret"); assert ss[0].reps == ["secret"]
ss[0].h["completed"](ss[0], True)
assert fins == [True]
d.repondre("encore"); assert ss[0].reps == ["secret"], "rien après la fin"

# échec → nouvelle session (polkit l'exige), message d'erreur, pas de fin
d, ss, fins, vue = cas(); d.demarrer()
ss[0].h["request"](ss[0], "Password:", False); d.repondre("mauvais")
ss[0].h["completed"](ss[0], False)
assert len(ss) == 2 and ss[0].annule and fins == [] and ("err", "Mot de passe incorrect. Réessayez.") in vue.ev
ss[1].h["request"](ss[1], "Password:", False); d.repondre("bon"); ss[1].h["completed"](ss[1], True)
assert fins == [True]

# une vieille session ne peut pas déclencher la fin
d, ss, fins, vue = cas(); d.demarrer(); d.changer_identite("autre")
assert len(ss) == 2 and ss[0].annule and ss[1].ident == "autre"
ss[0].h["completed"](ss[0], True); assert fins == []
ss[0].h["request"](ss[0], "Password:", False); assert not [e for e in vue.ev if e[0] == "q"]

# annulation
d, ss, fins, vue = cas(); d.demarrer(); d.annuler(); d.annuler()
assert fins == [False] and ss[0].annule
ss[0].h["completed"](ss[0], True); assert fins == [False], "annulé : jamais autorisé après coup"

# erreurs/infos PAM relayées telles quelles
d, ss, fins, vue = cas(); d.demarrer()
ss[0].h["show-info"](ss[0], "Touchez le capteur"); ss[0].h["show-error"](ss[0], "boum")
assert ("info", "Touchez le capteur") in vue.ev and ("err", "boum") in vue.ev
print("OK polkit logique")

# interface et enregistrement
Agent, Gio, GLib, Polkit, Gtk = pk.interface()
src = open(rac / "config/includes.chroot/usr/local/bin/pontis-polkit").read()
assert "print(" not in src.replace('print(f"pontis-polkit : enregistrement', ""), "aucun print susceptible de fuiter un secret"
os.environ["XDG_SESSION_ID"] = "c2"
v = pk.args_enregistrement(GLib, "fr_FR.UTF-8")
assert v.get_type_string() == "((sa{sv})ss)" and v.unpack()[0][0] == "unix-session"
os.environ["XDG_SESSION_ID"] = "c2; rm"   # valeur douteuse : ignorée
assert pk.args_enregistrement(GLib, "C").unpack()[0][0] == "unix-process"
print("OK polkit interface")
