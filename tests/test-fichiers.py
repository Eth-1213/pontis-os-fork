#!/usr/bin/python3
"""Teste l'application Fichiers. Lancer : xvfb-run -a python3 tests/test-fichiers.py"""
import importlib.machinery, importlib.util, os, sys, tempfile, time
from pathlib import Path

perso = Path(tempfile.mkdtemp())
os.environ.update(HOME=str(perso), XDG_CONFIG_HOME=str(perso / ".config"), XDG_DATA_HOME=str(perso / ".local/share"),
                  LANG="C.UTF-8", LC_ALL="C.UTF-8")
chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-fichiers"
spec = importlib.util.spec_from_loader("fichiers", importlib.machinery.SourceFileLoader("fichiers", str(chemin)))
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
import traductions_fichiers as trad

racine = perso / "essai"; racine.mkdir()
(racine / "b.txt").write_text("b"); (racine / "É.txt").write_text("e"); (racine / "a").mkdir()
(racine / "a" / "x.txt").write_text("x"); (racine / ".cache").mkdir()
noms = lambda elements: [e.nom for e in elements]

# Tri : dossiers d'abord, sans tenir compte de la casse, cachés masqués
assert noms(f.lister(racine, False)) == ["a", "b.txt", "É.txt"]
assert ".cache" in noms(f.lister(racine, True))
# Copie sans écrasement
c1 = f.copier(racine / "b.txt", racine, False); c2 = f.copier(racine / "b.txt", racine, False)
assert (c1.name, c2.name) == ("b (2).txt", "b (3).txt"), (c1, c2)
# Copie récursive avec progression, refus dans soi-même, déplacement
octets = []
f.copier(racine / "a", racine, False, octets.append); assert (racine / "a (2)" / "x.txt").exists() and sum(octets) == 1
for deplacer in (False, True):
    try: f.copier(racine / "a", racine / "a", deplacer); raise SystemExit("dossier mis dans lui-même")
    except OSError: pass
f.copier(racine / "É.txt", racine / "a", True); assert (racine / "a" / "É.txt").exists() and not (racine / "É.txt").exists()
assert f.taille_lisible(999) == "999 B" and f.taille_lisible(1500, "fr") == "1,5 Ko"
assert noms(f.chercher(racine, "X.T")) == ["x.txt", "x.txt"]
assert trad.langue({"LANG": "fr_FR.UTF-8"}) == "fr" and trad.langue({"LANG": "nl_NL"}) == "en"

# Fenêtre réelle, sans fil ni animation
Gtk, Gdk, Gio = f.Gtk, f.Gdk, f.Gio
f.charger_style(Gdk.Screen.get_default())
fen = f.Fichiers(Gtk.Application(application_id="org.pontis.Test", flags=Gio.ApplicationFlags.NON_UNIQUE),
                 racine, synchrone=True)


def attendre():
    for _ in range(25):          # laisser à GTK le temps de placer les widgets
        time.sleep(.01)
        while Gtk.events_pending():
            Gtk.main_iteration()


attendre()
assert noms(fen.elements)[0] == "a" and "b.txt" in noms(fen.elements)
fen.aller(racine / "a"); assert fen.dossier == (racine / "a").resolve()
fen.aller_historique(-1); assert fen.dossier == racine.resolve()
fen.aller_historique(1); fen.monter(); assert fen.dossier == racine.resolve()
fen.basculer_caches(); assert ".cache" in noms(fen.elements); fen.basculer_caches()

# Les quatre vues, les lieux et la recherche se dessinent
for vue in f.VUES:
    fen.changer_vue(vue); attendre(); assert fen.vue == vue and fen.toile.zones
for lieu in ("recents", "apps"):
    fen.aller(None, lieu=lieu); attendre(); assert fen.lieu == lieu
fen.aller(racine); fen.changer_vue("icones"); attendre()
fen.ouvrir_recherche(); fen.champ.set_text("x.t"); fen.rechercher(); assert noms(fen.elements) == ["x.txt", "x.txt"]
fen.aller(racine); fen.changer_vue("icones"); attendre()
assert not fen.champ.get_visible()

# Sélection : un, plusieurs avec Maj, tout ; copier-coller
b = str(racine / "b.txt")
fen.choisir([b]); assert fen.selection() == [b] and fen.seul().genre == "texte" and fen.genre(fen.seul()) == "Text"
fen.etendre(str(racine / "b (3).txt")); assert len(fen.selection()) >= 2
fen.choisir([b]); fen.mettre_en_presse(False); assert f.Fichiers.presse == (False, [b])
fen.aller(racine / "a"); fen.coller(); assert (racine / "a" / "b.txt").exists()
fen.aller(racine); fen.creer_dossier("Projets"); assert (racine / "Projets").is_dir()
fen.donner_nom(str(racine / "Projets"), "Plans"); assert (racine / "Plans").is_dir()
try: fen.donner_nom(str(racine / "Plans"), "a"); raise SystemExit("nom déjà pris accepté")
except OSError: pass
assert len(fen.entrees_contexte()) >= 4
fen.choisir([b]); assert any(e and e[0] == "mettre_corbeille" for e in fen.entrees_contexte())


# Glisser-déposer
def glisser_sur(sources, x, y, etat=0):
    fen.choisir(sources); attendre()
    px, py = fen.toile.translate_coordinates(fen.calque_total, *map(int, fen.toile.places[sources[0]]))
    fen.commencer_glisser(px, py); fen.glisser(x, y, Gdk.ModifierType(etat))
    action = fen.glisse["verdict"][0]
    fen.lacher(x, y, Gdk.ModifierType(etat)); attendre()
    assert fen.glisse is None
    return action


def sur(nom):
    c = str(racine / nom)
    return fen.toile.translate_coordinates(fen.calque_total, *map(int, fen.toile.places[c]))


attendre()
assert glisser_sur([b], *sur("b (2).txt")) == "interdit" and Path(b).exists()
assert glisser_sur([str(racine / "Plans")], *sur("Plans")) is None
assert glisser_sur([str(racine / "b (2).txt")], *sur("Plans"), int(Gdk.ModifierType.CONTROL_MASK)) == "copier"
assert (racine / "Plans" / "b (2).txt").exists() and (racine / "b (2).txt").exists()
assert glisser_sur([str(racine / "b (2).txt"), str(racine / "b (3).txt")], *sur("a")) == "deplacer"
assert (racine / "a" / "b (3).txt").exists() and not (racine / "b (3).txt").exists()

# sous le dernier favori : un dossier devient favori
x, y = fen.titre_emplacements.translate_coordinates(fen.calque_total, 20, 2)
assert glisser_sur([str(racine / "Plans")], x, y) == "favori"
assert fen.favoris() == [racine / "Plans"] and str(racine / "Plans") in fen.lieux
attendre()
x, y = fen.lieux[str(racine / "Plans")].translate_coordinates(fen.calque_total, 20, 8)
assert glisser_sur([b], x, y) == "deplacer" and (racine / "Plans" / "b.txt").exists()

# la souris : clic, rectangle de sélection, puis glisser la sélection sur un dossier
class Ev:
    def __init__(self, x, y, etat=0, type=Gdk.EventType.BUTTON_PRESS):
        self.x, self.y, self.button, self.type, self.state = x, y, 1, type, Gdk.ModifierType(etat)


fen.aller(racine); attendre()
for nom in ("un.txt", "deux.txt"):
    (racine / nom).write_text(nom)
fen.recharger(); attendre()
toile = fen.toile
c1, c2 = toile.places[str(racine / "un.txt")], toile.places[str(racine / "deux.txt")]
toile.appui(None, Ev(*c1)); toile.relache(None, Ev(*c1)); assert fen.selection() == [str(racine / "un.txt")]
toile.appui(None, Ev(4, 2)); assert not fen.choix
toile.mouvement(None, Ev(toile.get_allocated_width() - 4, toile.get_allocated_height() - 4))
assert toile.rect and len(fen.choix) == len(fen.elements); toile.relache(None, Ev(0, 0)); assert not toile.rect
fen.choisir([str(racine / "un.txt"), str(racine / "deux.txt")])
toile.appui(None, Ev(*c1)); toile.mouvement(None, Ev(c1[0] + 30, c1[1] + 30)); assert fen.glisse
cible = toile.places[str(racine / "a")]
toile.mouvement(None, Ev(*cible)); assert fen.glisse["verdict"][0] == "deplacer"
toile.relache(None, Ev(*cible)); attendre()
assert (racine / "a" / "un.txt").exists() and (racine / "a" / "deux.txt").exists() and not fen.glisse

# la corbeille n'est plus dans la barre de côté : elle est dans le dock
assert "corbeille" not in fen.lieux
# Les favoris : toujours là, et protégés
import dossiers
proteges = [c for _cle, c in dossiers.favoris()]
assert all(c.is_dir() and str(c) in fen.lieux for c in proteges) and dossiers.protege(perso)
assert not dossiers.protege(racine)
messages = []
fen.erreur = messages.append
fen.supprimer([str(proteges[0])]); fen.donner_nom(str(proteges[1]), "autre"); fen.transferer([proteges[2]], racine, True)
assert all(c.is_dir() for c in proteges) and messages == [fen.t["protege"]] * 3
del fen.erreur
assert any(e[0] for e in fen.entrees_tri() if e)


# La question avant de supprimer : Échap et « Annuler » gardent, Entrée et « Empty Trash » suppriment
def repondre(geste):
    def agir():
        boutons = fen.question.get_child().get_children()[0].get_children()[-1].get_children()
        if geste < 2:                              # 0 ou 1 : clic sur ce bouton ; sinon une touche
            boutons[geste].clicked()
        else:
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.key.keyval = geste
            fen.emit("key-press-event", ev)
        return False
    f.GLib.timeout_add(150, agir)
    return fen.confirmer_effacement(3, True)


assert repondre(Gdk.KEY_Escape) is False and repondre(0) is False
assert repondre(Gdk.KEY_Return) is True and repondre(1) is True
assert fen.question is None
# Le bouton « Vider » : seulement dans la corbeille, et seulement si elle contient quelque chose
try:
    fen.aller(None, lieu="corbeille")
    assert fen.groupe_vider.get_visible() == bool(fen.elements)
except OSError as e:
    print("corbeille indisponible ici :", e)
fen.aller(racine)
assert not fen.groupe_vider.get_visible()
print("Application Fichiers : OK")
