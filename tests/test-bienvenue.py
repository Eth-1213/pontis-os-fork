import math, importlib.machinery, importlib.util, json, os, tempfile
from pathlib import Path
rac = Path(__file__).resolve().parent.parent
l = importlib.machinery.SourceFileLoader("bv", str(rac / "config/includes.chroot/usr/local/bin/pontis-bienvenue"))
s = importlib.util.spec_from_loader("bv", l); b = importlib.util.module_from_spec(s); l.exec_module(b)
d = Path(tempfile.mkdtemp())
(d / "live").write_text("quiet boot=live components splash"); (d / "normal").write_text("quiet splash root=/dev/vda1")
assert b.en_session_live(d / "live") and not b.en_session_live(d / "normal") and not b.en_session_live(d / "absent")
cfg = d / "cfg"
assert b.doit_s_ouvrir(config=cfg, cmdline=d / "normal")            # premier démarrage installé
assert not b.doit_s_ouvrir(config=cfg, cmdline=d / "live")          # jamais dans la session live
assert b.doit_s_ouvrir(forcer=True, config=cfg, cmdline=d / "live")
b.marquer_fait(cfg)
assert not b.doit_s_ouvrir(config=cfg, cmdline=d / "normal")        # une seule fois
n = len(b.ETAPES); assert n == len(b.PAGES) == 8
assert b.etape_suivante(0, -1) == 0 and b.etape_suivante(n - 1) == n - 1 and b.etape_suivante(1) == 2
assert [b.barres_signal(x) for x in (0, 10, 30, 60, 100)] == [0, 1, 2, 3, 4]
assert b.mauvais_mot_de_passe("Secrets were required, but not provided") and not b.mauvais_mot_de_passe("No network with SSID found")
for f in ("conditions.png", "apparence.png", "pret.png", "terres.txt"):
    assert (b.images_bienvenue() / f).is_file(), f
import sys; sys.path.insert(0, str(rac / 'config/includes.chroot/usr/local/lib/pontis'))
import traductions_bienvenue as tr
ref = set(tr.T['en'])
for lg, dd in tr.T.items():
    assert set(dd) == ref, (lg, set(dd) ^ ref)
    assert len(dd['regions']) == len(tr.REGIONS_CODES)
    for k, v in dd.items():
        if k != 'regions':
            assert tr.champs(v) == tr.champs(tr.T['en'][k]), (lg, k)
assert [c for _, c in tr.LANGUES] == list(tr.T)
assert tr.texte('xx', 'retour') == 'Back' and tr.texte('de', 'wifi_ok', ssid='Box') == 'Mit Box verbunden.'
assert all(m in tr.BOUTON_SALUT for m in b.SALUTS)
assert len(b.SALUTS) == len(tr.LANGUES)   # un mot par langue disponible
assert len(set(b.SALUTS)) == len(b.SALUTS) == len(tr.BOUTON_SALUT) == len(set(tr.BOUTON_SALUT.values()))
assert b.locale_pour("fr", "CH") == "fr_CH.UTF-8" and b.locale_pour("fr; rm", "CH") is None and b.locale_pour("fr", "ch") is None and b.locale_pour("", "FR") is None
assert b.locale_actuelle({"LANG": "es_MX.UTF-8"}) == ("es", "MX") and b.locale_actuelle({"LANG": "C"}) == ("en", "US")
assert b.nom_valide("  Ada\n\x00 Lovelace ") == "Ada Lovelace" and b.nom_valide("x" * 99) == "x" * 64 and b.nom_valide(None) == ""
c2 = d / "pf" / "pontis"
assert b.enregistrer_profil("fr", "BE", "Zoé", 9, c2) == ["locale.conf", "labwc/environment", "profil.json"]
assert (c2.parent / "locale.conf").read_text() == "LANG=fr_BE.UTF-8\n" and json.loads((c2 / "profil.json").read_text())["avatar"] == 9 % len(b.AVATARS)
assert b.enregistrer_profil("x y", "BE", "", 0, d / "vide" / "pontis") == [] and not (d / "vide").exists()
assert b.compte.locale_reelle("ja_CH.UTF-8") == "ja_JP.UTF-8" and b.compte.locale_reelle("fr_CH.UTF-8") == "fr_CH.UTF-8" and b.compte.locale_reelle(None) is None
assert set(b.compte.PAR_LANGUE) == {c for _, c in b.LANGUES} and all(v in b.compte.LOCALES for v in b.compte.PAR_LANGUE.values())
hook = (rac / "config/hooks/normal/0100-pontis.hook.chroot").read_text()
assert all(l in hook for l in b.compte.LOCALES)
env = d / "env" / "labwc"; env.mkdir(parents=True); (env / "environment").write_text("XKB_DEFAULT_LAYOUT=ch\nLANG=C\n")
b.compte.ecrire_environnement(d / "env", "it_CH.UTF-8")
assert (env / "environment").read_text() == "XKB_DEFAULT_LAYOUT=ch\nLANG=it_CH.UTF-8\nLANGUAGE=it_CH:it\nLC_TIME=it_CH.UTF-8\nLC_NUMERIC=it_CH.UTF-8\nLC_MONETARY=it_CH.UTF-8\nLC_PAPER=it_CH.UTF-8\nLC_MEASUREMENT=it_CH.UTF-8\n"
print("OK bienvenue (logique)")
os.environ["XDG_CONFIG_HOME"] = str(d / "x"); b.CONFIG = d / "x" / "pontis"
fen, Gtk = b.interface(0, plein_ecran=False, animer=False)
for _ in range(n - 1):
    fen.aller(1)
assert fen.etape == n - 1 and fen.suite.get_label() == "Get started"
fen.aller(-1); assert fen.etape == n - 2
fen.montrer(b.ETAPES.index("Conditions")); assert fen.suite.get_label() == "Agree"
fen.montrer(0); assert not fen.points.get_visible()
# avant le choix de la langue : anglais ; puis tout change tout de suite
assert fen.ui == "en" and fen.retour.get_label() == "Back"
fen.choisir_langue("de"); assert fen.ui == "de" and fen.retour.get_label() == "Zurück"
fen.montrer(b.ETAPES.index("Conditions")); assert fen.suite.get_label() == "Zustimmen"
fen.choisir_langue("es"); assert fen.retour.get_label() == "Atrás" and fen.suite.get_label() == "Aceptar"
assert fen.lignes_region[0][0].get_child().get_text() == "Francia" and fen.lignes_region[12][0].get_child().get_text() == "Estados Unidos"
fen.choisir_langue("fr"); fen.montrer(0)
fen.depart = None; assert fen.etiquette_accueil() == "Continue"      # on commence par « hello »
import time as _t; fen.depart = _t.monotonic() - 3.7 * 1.0
fen.depart = __import__("gi").repository.GLib.get_monotonic_time() / 1e6 - 4.0    # 2e mot : bonjour
assert fen.etiquette_accueil() == "Continuer"
fen.choisir_langue("en"); fen.montrer(0)
# profil : « Continuer » attend un nom ; le mot de passe se déplie dans la ligne du réseau choisi
fen.montrer(b.ETAPES.index("Profil")); assert not fen.suite.get_sensitive()
fen.nom.set_text("Ada"); assert fen.suite.get_sensitive()
fen.nom.set_text(""); assert not fen.suite.get_sensitive()
fen.choisir_avatar(2); assert fen.avatar == 2 and fen.avatar_avant == 0
fen.montrer(b.ETAPES.index("Wi-Fi"))
fen.afficher_reseaux([{"ssid": "Box", "signal": 80, "securise": True, "actif": False},
                      {"ssid": "Libre", "signal": 30, "securise": False, "actif": False}], None)
ligne, autre = fen.liste_wifi.get_children()
fen.liste_wifi.select_row(ligne); assert ligne.volet.get_reveal_child() and not autre.volet.get_reveal_child()
assert fen.mdp is ligne.mdp
fen.fin_connexion((None, "Secrets were required, but not provided"), ligne.bouton, True)
assert fen.wifi_vu == "erreur" and fen.etat_wifi.get_text() == tr.texte("en", "wifi_mauvais")
fen.afficher_reseaux([{"ssid": "Box", "signal": 80, "securise": True, "actif": True}], None)
assert fen.wifi_vu == "ok" and fen.suite.get_label() == fen.t("continuer")
# connexion Wi-Fi : les barres tournent sans à-coup et se posent exactement à leur place
import dessins_bienvenue as db
for arret in (db.WIFI_TOUR_MIN, 2.37, 9.0):
    angles, couleur = db.rotation_wifi(arret + db.WIFI_ARRET, arret)
    assert all(abs(math.remainder(a, 2 * math.pi)) < 1e-6 for a in angles) and couleur > 1 - 1e-6
    suite = [db.rotation_wifi(k * (arret + db.WIFI_ARRET) / 600, arret)[0][1] for k in range(601)]
    assert all(0 <= b - a < .5 for a, b in zip(suite, suite[1:]))
# rien n'est coupé pendant la rotation
import cairo
for arret in (db.WIFI_TOUR_MIN, 2.37):
    for k in range(91):
        zone = cairo.ImageSurface(cairo.FORMAT_ARGB32, 190, 190)
        db.dessiner_wifi(cairo.Context(zone), 190, 190, tour=(db.rotation_wifi(k * (arret + db.WIFI_ARRET) / 90, arret)[0], db.WIFI_ETAGES))
        zone.flush(); px = bytes(zone.get_data()); pas = zone.get_stride()
        bord = px[:pas] + px[-pas:] + b"".join(px[j * pas:j * pas + 4] + px[j * pas + 189 * 4:j * pas + 190 * 4] for j in range(190))
        assert max(bord[3::4]) < 8, (arret, k)
assert db.teintes_wifi("ok") == db.WIFI_VERTS and db.teintes_wifi("cnx") == db.WIFI_ETAGES
# après l'ouverture, les changements d'état du Wi-Fi ne la rejouent pas
rejoue = []; fen.anims["p_wifi"].jouer = lambda *a: rejoue.append(a); avant, fen.animer = fen.animer, True
for vu in ("repos", "erreur", "repos", "ok"):
    fen.montrer_wifi(vu, secouer=vu == "erreur")
fen.animer = avant; del fen.anims["p_wifi"].jouer
assert rejoue == []
fen.region = "US"; fen.choisir_region("CH"); assert fen.region == "CH" and fen.globe_cible == (8, 47)
# la roue des langues met la langue choisie devant ; changer de langue ne rejoue pas l'ouverture
fen.montrer(b.ETAPES.index("Langue")); joue = []
fen.jouer_page = joue.append
fen.choisir_langue("ja"); assert fen.roue_cible % len(tr.LANGUES) == [c for _, c in tr.LANGUES].index("ja") and not fen.roue_intro
assert joue == []
fen.montrer(b.ETAPES.index("Région")); assert joue == ["p_region"]
# aucune bulle ne touche le bord de sa zone, ni à l'ouverture ni en tournant
import cairo, dessins_bienvenue
codes = [c for _, c in tr.LANGUES]
for position, p in [(1, k / 40) for k in range(41)] + [(k / 20, 1) for k in range(20 * len(codes))]:
    zone = cairo.ImageSurface(cairo.FORMAT_ARGB32, 206, 206)
    dessins_bienvenue.dessiner_langues(cairo.Context(zone), 206, 206, codes, position, p); zone.flush()
    octets, pas = bytes(zone.get_data()), zone.get_stride()
    bords = octets[3:206 * 4:4] + octets[pas * 205 + 3:pas * 205 + 206 * 4:4] + octets[3::pas] + octets[205 * 4 + 3::pas]
    assert max(bords) < 12, (position, p, max(bords))
# rien n'est coché d'avance en Langue et Région ; au Style, « Clair » l'est déjà
(Path(os.environ["XDG_CONFIG_HOME"]) / "pontis" / "bienvenue-fait").unlink(missing_ok=True)
neuve = b.interface(0, plein_ecran=False, animer=False)[0]
for etape, choix in (("Langue", lambda: neuve.choisir_langue("fr")), ("Région", lambda: neuve.choisir_region("CH"))):
    neuve.montrer(b.ETAPES.index(etape)); assert not neuve.suite.get_sensitive(), etape
    assert neuve.listes[{"Langue": "p_langue", "Région": "p_region"}[etape]].get_selected_row() is None, etape
    choix(); assert neuve.suite.get_sensitive(), etape
demandes = []; vrai, b.style_theme = b.style_theme, lambda sombre, accent: demandes.append(sombre)
neuve.montrer(b.ETAPES.index("Apparence")); assert neuve.suite.get_sensitive() and demandes == [False]
assert neuve.cartes[False].get_style_context().has_class("choisie") and not neuve.cartes[True].get_style_context().has_class("choisie")
def fond_carte():
    return neuve.fournisseur.to_string().split(".verre {")[-1].split("}")[0]
assert "rgb(255,255,255)" in fond_carte()
neuve.choisir_theme(True); assert demandes == [False, True] and "rgb(29,29,30)" in fond_carte()
neuve.choisir_theme(False); assert "rgb(255,255,255)" in fond_carte()
assert not hasattr(neuve, "boutons_accent")
b.style_theme = vrai
assert not any(a.get_style_context().has_class("choisie") for a in neuve.avatars)
# passer de la langue (ligne au focus) à la région ne sélectionne rien tout seul
def tourner():
    for _ in range(60):
        while Gtk.events_pending():
            Gtk.main_iteration()
        _t.sleep(.01)
neuve = b.interface(0, plein_ecran=False, animer=False)[0]
neuve.montrer(1); tourner()
ligne = neuve.listes["p_langue"].get_children()[0]
ligne.grab_focus(); neuve.listes["p_langue"].select_row(ligne); tourner()
neuve.montrer(2); tourner()
assert neuve.listes["p_region"].get_selected_row() is None and "region" not in neuve.choisi
assert not neuve.suite.get_sensitive()
# les choix sont enregistrés seulement à la fin
fen.langue, fen.region, fen.avatar = "de", "CH", 2; fen.nom.set_text("  Ada \x07 Lovelace  ")
assert not (d / "x" / "locale.conf").exists()
b.Gtk_main_quit_orig = None
import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk as G
G.main_quit = lambda: None
fen.fermer(False); assert not (d / "x" / "locale.conf").exists() and (d / "x" / "pontis" / "bienvenue-fait").exists()
appels = []; b.compte.appliquer_compte = lambda nom, image=None: appels.append((nom, image))
fen.fermer(True)
assert (d / "x" / "locale.conf").read_text() == "LANG=de_CH.UTF-8\n"
import json; pr = json.loads((d / "x" / "pontis" / "profil.json").read_text()); assert pr == {"nom": "Ada Lovelace", "avatar": 2}
assert appels == [("Ada Lovelace", d / "x" / "pontis" / "avatar.png")] and appels[0][1].stat().st_size > 1000
assert (d / "x" / "labwc" / "environment").read_text() == "LANG=de_CH.UTF-8\nLANGUAGE=de_CH:de\nLC_TIME=de_CH.UTF-8\nLC_NUMERIC=de_CH.UTF-8\nLC_MONETARY=de_CH.UTF-8\nLC_PAPER=de_CH.UTF-8\nLC_MEASUREMENT=de_CH.UTF-8\n"
print("OK bienvenue (interface)")
