"""Inventaire et gestion des applications installées dans Pontis OS (sans interface graphique)."""
import glob, json, os, re, shutil, subprocess
from dataclasses import dataclass, field
from typing import Callable, List, Optional

# clé -> (nom affiché, icône, isolation)
SOURCES = {
    "windows": ("Windows", "application-x-ms-dos-executable", "Isolé (bubblewrap), un dossier par programme"),
    "android": ("Android", "pontis-android", "Conteneur Android séparé"),
    "debian": ("Debian", "application-vnd.debian.binary-package", "Non isolé : paquet du système"),
    "fedora": ("Fedora", "application-x-rpm", "Conteneur, mais votre dossier personnel est partagé"),
    "arch": ("Arch", "application-x-pontis-pacman", "Conteneur, mais votre dossier personnel est partagé"),
    "flatpak": ("Flatpak", "application-vnd.flatpak", "Bac à sable Flatpak"),
    "appimage": ("AppImage", "application-vnd.appimage", "Isolé (bubblewrap), dossier personnel séparé"),
}
# Venues de Linux : toujours installées, mais absentes de la fenêtre Applications et de la recherche.
CACHEES = {"zutty", "Waydroid", "gparted", "nm-connection-editor", "systemsettings", "kdesystemsettings", "vim"}
Etape = Callable[[], "tuple[bool, str]"]


@dataclass
class App:
    cle: str
    nom: str
    source: str
    icone: str = ""
    lancer: List[str] = field(default_factory=list)
    retirer: Optional[List[Etape]] = None   # None : ne peut pas être désinstallée ici
    systeme: bool = False


def home():
    return os.path.expanduser("~")

def donnees():
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(home(), ".local/share"), "pontis")

def menus():
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(home(), ".local/share"), "applications")

def lire_desktop(chemin):
    d, dedans = {}, False
    try:
        lignes = open(chemin, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return d
    for l in lignes:
        l = l.strip()
        if l.startswith("["):
            dedans = l == "[Desktop Entry]"
        elif dedans and "=" in l:
            k, _, v = l.partition("=")
            d.setdefault(k.strip(), v.strip())
    return d

def commande(argv, tolerant=False, env=None) -> Etape:
    def agir():
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=1800,
                               env={**os.environ, **(env or {})})
        except (OSError, subprocess.SubprocessError) as e:
            return tolerant, f"{argv[0]} : {e}"
        return (r.returncode == 0 or tolerant), (r.stdout + r.stderr).strip()
    return agir

def fonction(f) -> Etape:
    def agir():
        try:
            f()
            return True, ""
        except OSError as e:
            return False, str(e)
    return agir

def supprimer(*chemins):
    def f():
        for c in chemins:
            if os.path.isdir(c) and not os.path.islink(c):
                shutil.rmtree(c)
            elif os.path.lexists(c):
                os.remove(c)
    return fonction(f)

# ---------- Windows (Wine, un préfixe isolé par programme) ----------
def apps_windows():
    res = []
    entrees = glob.glob(os.path.join(menus(), "wine", "**", "*.desktop"), recursive=True)
    for pref in sorted(glob.glob(os.path.join(donnees(), "wine", "*"))):
        if not os.path.isdir(pref):
            continue
        dossier = os.path.basename(pref)
        try:
            meta = json.load(open(os.path.join(pref, "pontis.json"), encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        miens = []
        for e in entrees:
            try:
                if pref in open(e, encoding="utf-8", errors="replace").read():
                    miens.append(e)
            except OSError:
                pass
        d = lire_desktop(miens[0]) if miens else {}
        nom = meta.get("nom") or d.get("Name") or dossier
        if miens:
            lancer = ["gio", "launch", miens[0]]
        elif meta.get("exe") and os.path.exists(meta["exe"]):
            lancer = ["env", "WINEPREFIX=" + pref, "wine", "start", "/unix", meta["exe"]]
        else:
            lancer = []
        retirer = [commande(["env", "WINEPREFIX=" + pref, "wineserver", "-k"], tolerant=True),
                   supprimer(*miens, pref)]
        res.append(App("windows:" + dossier, nom, "windows", d.get("Icon", ""), lancer, retirer))
    return res

# ---------- Android (Waydroid) ----------
def apps_android():
    notes = []
    if not shutil.which("waydroid"):
        return [], notes
    try:
        sortie = subprocess.run(["waydroid", "app", "list"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        sortie = ""
    res, nom = [], None
    for l in sortie.splitlines():
        if l.startswith("Name:"):
            nom = l.split(":", 1)[1].strip()
        elif l.startswith("packageName:") and nom is not None:
            p = l.split(":", 1)[1].strip()
            sys_ = p.startswith(("com.android.", "org.lineageos.", "com.google.android."))
            res.append(App("android:" + p, nom, "android", "", ["waydroid", "app", "launch", p],
                           None if sys_ else [commande(["waydroid", "app", "remove", p])], sys_))
            nom = None
    if not res:
        notes.append("android")
    return res, notes

# ---------- Flatpak ----------
def apps_flatpak():
    if not shutil.which("flatpak"):
        return []
    try:
        sortie = subprocess.run(["flatpak", "list", "--app", "--columns=application,name"],
                                capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    res = []
    for l in sortie.splitlines():
        ident, _, nom = l.partition("\t")
        if ident.strip():
            res.append(App("flatpak:" + ident.strip(), nom.strip() or ident.strip(), "flatpak", ident.strip(),
                           ["flatpak", "run", ident.strip()],
                           [commande(["flatpak", "uninstall", "-y", "--noninteractive", ident.strip()])]))
    return res

# ---------- AppImage ----------
def apps_appimage():
    res = []
    for f in sorted(glob.glob(os.path.join(home(), "Applications", "*.AppImage"))):
        nom = os.path.basename(f)[:-9]
        res.append(App("appimage:" + nom, nom.replace("_", " "), "appimage", "",
                       ["pontis-bac", "appimage", f],
                       [supprimer(f, os.path.join(menus(), f"pontis-{nom}.desktop"),
                                  os.path.join(donnees(), "home", nom), os.path.join(donnees(), "cache", nom))]))
    return res

# ---------- Debian ----------
def apps_debian():
    dossier = os.environ.get("PONTIS_APPLICATIONS", "/usr/share/applications")
    base_f = os.environ.get("PONTIS_BASE", "/etc/pontis/paquets-initiaux")
    try:
        base = set(open(base_f, encoding="utf-8").read().split())
    except OSError:
        base = set()
    fichiers = {}
    for f in sorted(glob.glob(os.path.join(dossier, "*.desktop"))):
        d = lire_desktop(f)
        if d.get("Type") == "Application" and d.get("NoDisplay", "").lower() != "true" \
                and d.get("Hidden", "").lower() != "true" and d.get("Name"):
            fichiers[f] = d
    if not fichiers:
        return []
    try:
        sortie = subprocess.run(["dpkg", "-S", *fichiers], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    res, vus = [], set()
    for l in sortie.splitlines():
        paquets, _, chemin = l.rpartition(": ")
        paquet = paquets.split(",")[0].strip().split(":")[0]
        if chemin not in fichiers or paquet in vus:
            continue
        vus.add(paquet)
        d = fichiers[chemin]
        sys_ = paquet in base
        res.append(App("debian:" + paquet, d["Name"], "debian", d.get("Icon", ""), ["gio", "launch", chemin],
                       None if sys_ else [commande(["pkexec", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get",
                                                    "remove", "--autoremove", "-y", paquet])], sys_))
    return res

# ---------- Fedora et Arch (Distrobox) ----------
def apps_conteneurs():
    res = []
    for f in sorted(glob.glob(os.path.join(menus(), "*.desktop"))):
        d = lire_desktop(f)
        m = re.search(r"distrobox[- ]enter\s+(?:-n|--name)[ =](\S+)", d.get("Exec", ""))
        if not m:
            continue
        boite = m[1].strip("\"'")
        cle = {"pontis-fedora": "fedora", "pontis-arch": "arch"}.get(boite)
        if not cle:
            continue
        stem = os.path.basename(f)[:-8]
        app = stem[len(boite) + 1:] if stem.startswith(boite + "-") else stem
        chemin = f"/usr/share/applications/{app}.desktop"
        script = ('f="$1"; if command -v rpm >/dev/null; then p=$(rpm -qf "$f") && sudo dnf remove -y $p; '
                  'else p=$(pacman -Qqo "$f") && sudo pacman -Rns --noconfirm $p; fi')
        entrer = ["distrobox", "enter", "--name", boite, "--"]
        res.append(App(f"{cle}:{app}", re.sub(r"\s*\(on .*\)$", "", d.get("Name", app)), cle, d.get("Icon", ""),
                       ["gio", "launch", f],
                       [commande(entrer + ["sh", "-c", script, "sh", chemin]),
                        commande(entrer + ["distrobox-export", "--app", app, "--delete"], tolerant=True),
                        supprimer(f)]))
    return res

def scanner():
    """Renvoie (liste des applications, notes). Chaque source est isolée : une panne n'empêche pas les autres."""
    apps, notes = [], []
    for f in (apps_windows, apps_flatpak, apps_appimage, apps_debian, apps_conteneurs):
        try:
            apps += f()
        except Exception as e:  # une source cassée ne doit pas vider le hub
            notes.append(f"{f.__name__} : {e}")
    try:
        a, n = apps_android()
        apps += a
        notes += n
    except Exception as e:
        notes.append(f"apps_android : {e}")
    return apps, notes

def executer(app):
    """Exécute la désinstallation. Renvoie (réussite, message)."""
    if not app.retirer:
        return False, "Cette application ne peut pas être désinstallée ici."
    sortie = []
    for etape in app.retirer:
        ok, texte = etape()
        if texte:
            sortie.append(texte)
        if not ok:
            return False, "\n".join(sortie) or "Échec."
    return True, "\n".join(sortie)
