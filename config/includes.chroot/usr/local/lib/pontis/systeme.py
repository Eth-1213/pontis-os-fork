"""Réseau, Bluetooth, imprimantes, disques et son : ce que les Paramètres Pontis demandent au système.

Chaque fonction appelle un outil standard (nmcli, bluetoothctl, lpadmin, udisksctl, wpctl) sans passer par un shell.
Les valeurs venues de l'extérieur (noms de réseau, adresses, chemins) sont vérifiées avant d'arriver sur une ligne de commande,
et les mots de passe passent par l'entrée standard, jamais par les arguments (visibles dans `ps`).
"""
import json
import re
import subprocess

MAC = re.compile(r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$")
PERIPHERIQUE = re.compile(r"^/dev/[A-Za-z0-9]+$")
NOM_IMPRIMANTE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$")


class ErreurSysteme(Exception):
    pass


def lancer(commande, entree=None, delai=20):
    """(code, sortie, erreur). Un outil absent donne le code 127 au lieu d'une exception."""
    try:
        # Sans entrée fournie, stdin est fermé : un outil qui pose une question échoue au lieu de bloquer l'interface.
        r = subprocess.run(commande, input=entree, stdin=None if entree is not None else subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=delai)
        return r.returncode, r.stdout, r.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"« {commande[0]} » n’est pas installé."
    except subprocess.TimeoutExpired:
        return 124, "", "L’opération a pris trop de temps."


def exiger(resultat, message):
    code, _sortie, erreur = resultat
    if code != 0:
        raise ErreurSysteme(erreur.splitlines()[-1] if erreur else message)


# ---------------- Réseau (NetworkManager) ----------------
def separer_nmcli(ligne):
    """Découpe une ligne `nmcli -t` : « : » sépare les champs, « \\: » et « \\\\ » sont des caractères."""
    champs, courant, i = [], "", 0
    while i < len(ligne):
        c = ligne[i]
        if c == "\\" and i + 1 < len(ligne):
            courant += ligne[i + 1]; i += 2; continue
        if c == ":":
            champs.append(courant); courant = ""
        else:
            courant += c
        i += 1
    return champs + [courant]


def analyser_wifi(texte):
    """Sortie de `nmcli -t -f IN-USE,SSID,SIGNAL,SECURITY dev wifi list` → un réseau par nom, le plus fort d'abord."""
    reseaux = {}
    for ligne in texte.splitlines():
        champs = separer_nmcli(ligne)
        if len(champs) < 4 or not champs[1].strip():
            continue
        actif, ssid, signal, securite = champs[0].strip() == "*", champs[1], champs[2], champs[3].strip()
        r = dict(ssid=ssid, actif=actif, signal=int(signal) if signal.isdigit() else 0, securise=securite not in ("", "--"))
        ancien = reseaux.get(ssid)
        if ancien is None or r["actif"] or (not ancien["actif"] and r["signal"] > ancien["signal"]):
            reseaux[ssid] = r
    return sorted(reseaux.values(), key=lambda r: (not r["actif"], -r["signal"], r["ssid"].casefold()))


def wifi_actif():
    code, sortie, _ = lancer(["nmcli", "radio", "wifi"])
    return code == 0 and sortie.strip() == "enabled"


def wifi_activer(oui):
    exiger(lancer(["nmcli", "radio", "wifi", "on" if oui else "off"]), "Impossible de changer l’état du Wi-Fi.")


def wifi_liste(rescanner=True):
    code, sortie, erreur = lancer(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list",
                                   "--rescan", "yes" if rescanner else "no"], delai=30)
    if code != 0:
        raise ErreurSysteme(erreur or "Impossible de chercher les réseaux Wi-Fi.")
    return analyser_wifi(sortie)


def wifi_connecter(ssid, mot_de_passe=None):
    if not ssid or ssid.startswith("-") or len(ssid) > 32 or "\0" in ssid or "\n" in ssid:
        raise ErreurSysteme("Nom de réseau invalide.")
    commande = ["nmcli", "--ask", "--wait", "30", "dev", "wifi", "connect", ssid]
    exiger(lancer(commande, entree=(mot_de_passe + "\n") if mot_de_passe else "\n", delai=45),
           "Connexion impossible : mot de passe incorrect ou réseau hors de portée.")


def wifi_connus():
    """Noms des réseaux Wi-Fi déjà enregistrés (leur mot de passe est connu de NetworkManager)."""
    code, sortie, _ = lancer(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"])
    noms = set()
    for ligne in sortie.splitlines() if code == 0 else []:
        c = separer_nmcli(ligne)
        if len(c) >= 2 and c[1] in ("802-11-wireless", "wifi"):
            noms.add(c[0])
    return noms


def wifi_oublier(ssid):
    if not ssid or ssid.startswith("-"):
        raise ErreurSysteme("Nom de réseau invalide.")
    exiger(lancer(["nmcli", "connection", "delete", "id", ssid]), "Ce réseau n’est pas enregistré.")


def wifi_deconnecter():
    code, sortie, _ = lancer(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device"])
    for ligne in sortie.splitlines():
        d = separer_nmcli(ligne)
        if len(d) >= 3 and d[1] == "wifi" and d[2].startswith("connected"):
            exiger(lancer(["nmcli", "device", "disconnect", d[0]]), "Déconnexion impossible.")
            return


# ---------------- Bluetooth (bluez) ----------------
def valider_mac(mac):
    if not MAC.match(mac or ""):
        raise ErreurSysteme("Adresse Bluetooth invalide.")
    return mac.upper()


def analyser_appareils(texte):
    """Sortie de `bluetoothctl devices` → [(adresse, nom)]."""
    resultat = []
    for ligne in texte.splitlines():
        m = re.match(r"^(?:\[\w+\]\s*)?Device\s+(\S+)\s*(.*)$", ligne.strip())
        if m and MAC.match(m.group(1)):
            resultat.append((m.group(1).upper(), m.group(2).strip() or m.group(1)))
    return resultat


def analyser_info(texte):
    """Sortie de `bluetoothctl info` → {paired, connected, trusted, icon}."""
    valeurs = dict(re.findall(r"^\s*(\w+):\s*(.*)$", texte, re.M))
    oui = lambda cle: valeurs.get(cle, "no").strip() == "yes"
    return dict(paired=oui("Paired"), connected=oui("Connected"), trusted=oui("Trusted"), icon=valeurs.get("Icon", "").strip())


def bluetooth_actif():
    code, sortie, _ = lancer(["bluetoothctl", "show"])
    return code == 0 and "Powered: yes" in sortie


def bluetooth_activer(oui):
    exiger(lancer(["bluetoothctl", "power", "on" if oui else "off"]), "Impossible de changer l’état du Bluetooth.")


def bluetooth_liste():
    code, sortie, erreur = lancer(["bluetoothctl", "devices"])
    if code != 0:
        raise ErreurSysteme(erreur or "Bluetooth indisponible.")
    appareils = []
    for mac, nom in analyser_appareils(sortie):
        info = analyser_info(lancer(["bluetoothctl", "info", mac])[1])
        appareils.append(dict(mac=mac, nom=nom, **info))
    return sorted(appareils, key=lambda a: (not a["connected"], not a["paired"], a["nom"].casefold()))


def bluetooth_chercher(secondes=8):
    lancer(["bluetoothctl", "--timeout", str(int(secondes)), "scan", "on"], delai=secondes + 10)


def bluetooth_agir(action, mac):
    """action : connecter, deconnecter, associer, oublier."""
    mac = valider_mac(mac)
    if action == "associer":
        exiger(lancer(["bluetoothctl", "pair", mac], delai=40), "Association impossible : l’appareil est-il en mode appairage ?")
        lancer(["bluetoothctl", "trust", mac])
        exiger(lancer(["bluetoothctl", "connect", mac], delai=30), "Appareil associé mais connexion impossible.")
    elif action == "connecter":
        exiger(lancer(["bluetoothctl", "connect", mac], delai=30), "Connexion impossible.")
    elif action == "deconnecter":
        exiger(lancer(["bluetoothctl", "disconnect", mac]), "Déconnexion impossible.")
    elif action == "oublier":
        exiger(lancer(["bluetoothctl", "remove", mac]), "Impossible d’oublier cet appareil.")
    else:
        raise ErreurSysteme("Action inconnue.")


# ---------------- Imprimantes (CUPS) ----------------
def analyser_imprimantes(texte):
    """Sortie de `lpstat -p -d` → [{nom, etat, defaut}]."""
    defaut = None
    m = re.search(r"system default destination:\s*(\S+)", texte)
    if m:
        defaut = m.group(1)
    imprimantes = []
    for ligne in texte.splitlines():
        m = re.match(r"^printer\s+(\S+)\s+(.*)$", ligne)
        if m:
            reste = m.group(2).lower()
            etat = "désactivée" if "disabled" in reste else "en cours d’impression" if "now printing" in reste else "prête" if "idle" in reste else "inconnu"
            imprimantes.append(dict(nom=m.group(1), etat=etat, defaut=m.group(1) == defaut))
    return imprimantes


def imprimantes_liste():
    code, sortie, erreur = lancer(["lpstat", "-p", "-d"])
    if code == 127:
        raise ErreurSysteme(erreur)
    return analyser_imprimantes(sortie)  # code 1 avec « aucune destination » : simplement vide


def analyser_peripheriques(texte):
    """Sortie de `lpinfo -v` → [(uri, type)] pour les imprimantes réseau et USB seulement."""
    resultat = []
    for ligne in texte.splitlines():
        type_, _, uri = ligne.strip().partition(" ")
        if type_ in ("network", "direct") and re.match(r"^(ipp|ipps|socket|lpd|usb|dnssd|hp)://", uri.strip()):
            resultat.append((uri.strip(), type_))
    return resultat


def imprimantes_decouvrir():
    code, sortie, erreur = lancer(["lpinfo", "-v"], delai=40)
    if code != 0:
        raise ErreurSysteme(erreur or "Recherche d’imprimantes impossible.")
    return analyser_peripheriques(sortie)


def nom_pour_uri(uri):
    nom = re.sub(r"[^A-Za-z0-9_-]+", "_", re.sub(r"^\w+://", "", uri)).strip("_")[:40]
    return nom or "Imprimante"


def _privilegie(commande):
    """Essaie sans privilèges (groupe lpadmin), puis avec la fenêtre d'authentification."""
    resultat = lancer(commande)
    if resultat[0] != 0 and re.search(r"forbidden|not authorized|permission|unauthorized", resultat[2], re.I):
        resultat = lancer(["pkexec", *commande], delai=60)
    return resultat


def imprimante_ajouter(uri, nom=None):
    nom = nom or nom_pour_uri(uri)
    if not NOM_IMPRIMANTE.match(nom) or not re.match(r"^(ipp|ipps|socket|lpd|usb|dnssd|hp)://\S+$", uri):
        raise ErreurSysteme("Imprimante invalide.")
    exiger(_privilegie(["lpadmin", "-p", nom, "-E", "-v", uri, "-m", "everywhere"]),
           "Ajout impossible : cette imprimante n’est pas compatible avec l’impression sans pilote.")
    return nom


def imprimante_agir(action, nom):
    """action : defaut, retirer, annuler, essai."""
    if not NOM_IMPRIMANTE.match(nom or ""):
        raise ErreurSysteme("Nom d’imprimante invalide.")
    if action == "defaut":
        exiger(_privilegie(["lpadmin", "-d", nom]), "Impossible de définir l’imprimante par défaut.")
    elif action == "retirer":
        exiger(_privilegie(["lpadmin", "-x", nom]), "Impossible de retirer l’imprimante.")
    elif action == "annuler":
        exiger(lancer(["cancel", "-a", nom]), "Impossible d’annuler les impressions.")
    elif action == "essai":
        exiger(lancer(["lp", "-d", nom, "/usr/share/cups/data/testprint"]), "Impossible d’imprimer la page d’essai.")
    else:
        raise ErreurSysteme("Action inconnue.")


# ---------------- Disques (lsblk, udisks2) ----------------
SYSTEME = ("/", "/boot", "/boot/efi", "/usr", "/var", "/home")


def analyser_disques(texte):
    """Sortie JSON de `lsblk -J -b -o …` → [{chemin, nom, taille, amovible, partitions: [...]}]. Ignore loop, zram, cd-rom."""
    try:
        racine = json.loads(texte)["blockdevices"]
    except (ValueError, KeyError, TypeError):
        raise ErreurSysteme("Liste des disques illisible.")
    entier = lambda v: int(v) if str(v or "").isdigit() else 0

    def montages(n):
        liste = n.get("mountpoints") or [n.get("mountpoint")]
        return [m for m in liste if m]

    def partition(n):
        m = montages(n)
        return dict(chemin=n.get("path") or "/dev/" + n["name"], nom=n.get("label") or n["name"], systeme_fichiers=n.get("fstype") or "",
                    taille=entier(n.get("size")), utilise=entier(n.get("fsused")), montage=m[0] if m else "",
                    protege=any(x in SYSTEME or x == "[SWAP]" for x in m))

    disques = []
    for d in racine:
        if d.get("type") != "disk" or d["name"].startswith(("loop", "zram", "sr", "ram")):
            continue
        parts = [partition(p) for p in d.get("children", []) if p.get("type") in ("part", "crypt", "lvm")]
        if not parts and d.get("fstype"):
            parts = [partition(d)]
        disques.append(dict(chemin=d.get("path") or "/dev/" + d["name"], nom=(d.get("model") or "").strip() or d["name"],
                            taille=entier(d.get("size")), amovible=str(d.get("rm")) in ("1", "True", "true"), partitions=parts))
    return disques


def disques_liste():
    code, sortie, erreur = lancer(["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,TYPE,FSTYPE,LABEL,MOUNTPOINTS,RM,MODEL,FSUSED"])
    if code != 0:  # anciennes versions sans MOUNTPOINTS ou FSUSED
        code, sortie, erreur = lancer(["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,TYPE,FSTYPE,LABEL,MOUNTPOINT,RM,MODEL"])
    if code != 0:
        raise ErreurSysteme(erreur or "Liste des disques indisponible.")
    return analyser_disques(sortie)


def disque_agir(action, chemin):
    """action : monter, demonter, ejecter. Le chemin doit être connu de lsblk et un volume système n'est jamais démonté."""
    if not PERIPHERIQUE.match(chemin or ""):
        raise ErreurSysteme("Périphérique invalide.")
    connus = {p["chemin"]: p for d in disques_liste() for p in d["partitions"]}
    disques = {d["chemin"]: d for d in disques_liste()}
    if action == "ejecter":
        if chemin not in disques or not disques[chemin]["amovible"]:
            raise ErreurSysteme("Seuls les disques amovibles peuvent être éjectés.")
        if any(p["montage"] for p in disques[chemin]["partitions"]):
            raise ErreurSysteme("Démontez d’abord les volumes de ce disque.")
        exiger(lancer(["udisksctl", "power-off", "-b", chemin]), "Éjection impossible.")
        return
    if chemin not in connus:
        raise ErreurSysteme("Volume inconnu.")
    if action == "monter":
        exiger(lancer(["udisksctl", "mount", "-b", chemin]), "Montage impossible.")
    elif action == "demonter":
        if connus[chemin]["protege"]:
            raise ErreurSysteme("Ce volume est utilisé par le système.")
        exiger(lancer(["udisksctl", "unmount", "-b", chemin]), "Démontage impossible : un programme utilise ce volume.")
    else:
        raise ErreurSysteme("Action inconnue.")


def taille_lisible(octets):
    for unite, d in (("To", 1000 ** 4), ("Go", 1000 ** 3), ("Mo", 1000 ** 2), ("Ko", 1000)):
        if octets >= d:
            return f"{octets / d:.1f} {unite}".replace(".", ",")
    return f"{octets} o"


# ---------------- Son (PipeWire / wpctl) ----------------
def analyser_audio(texte):
    """Sortie de `wpctl status` → {"sorties": [...], "entrees": [...]}, chaque élément {id, nom, defaut, volume, muet}."""
    resultat, section = {"sorties": [], "entrees": []}, None
    for brut in texte.splitlines():
        ligne = re.sub(r"^[\s│├└─]+", "", brut)
        if re.match(r"^(Sinks|Sources|Streams|Filters|Devices|Clients|Video|Settings|Default Configuration)\b", ligne) or \
                re.match(r"^(PipeWire|Audio|Video|Settings)\b", ligne):
            section = {"Sinks": "sorties", "Sources": "entrees"}.get(ligne.split(":")[0])
            continue
        m = re.match(r"^(\*)?\s*(\d+)\.\s+(.+?)(?:\s+\[vol:\s*([\d.]+)(\s+MUTED)?\])?\s*$", ligne)
        if section and m:
            resultat[section].append(dict(id=int(m.group(2)), nom=m.group(3).strip(), defaut=bool(m.group(1)),
                                          volume=round(float(m.group(4)) * 100) if m.group(4) else None, muet=bool(m.group(5))))
    return resultat


def audio_liste():
    code, sortie, erreur = lancer(["wpctl", "status"])
    if code != 0:
        raise ErreurSysteme(erreur or "Audio indisponible.")
    return analyser_audio(sortie)


def audio_defaut(identifiant):
    exiger(lancer(["wpctl", "set-default", str(int(identifiant))]), "Impossible de changer le périphérique.")


# ---------------- Écrans (wlr-randr) ----------------
TRANSFORMATIONS = ("normal", "90", "180", "270", "flipped", "flipped-90", "flipped-180", "flipped-270")
NOM_ECRAN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def analyser_ecrans(texte):
    """Sortie de `wlr-randr` → [{nom, description, actif, modes: [{largeur, hauteur, hz, courant, prefere}], position, transform, echelle}]."""
    ecrans = []
    for ligne in texte.splitlines():
        if not ligne.strip():
            continue
        if not ligne[0].isspace():
            nom, _, reste = ligne.partition(" ")
            ecrans.append(dict(nom=nom, description=reste.strip().strip('"'), actif=True, modes=[], position=(0, 0), transform="normal", echelle=1.0))
            continue
        if not ecrans:
            continue
        e, t = ecrans[-1], ligne.strip()
        m = re.match(r"^(\d+)x(\d+) px, ([\d.]+) Hz(?: \((.*)\))?$", t)
        if m:
            drapeaux = m.group(4) or ""
            e["modes"].append(dict(largeur=int(m.group(1)), hauteur=int(m.group(2)), hz=float(m.group(3)),
                                   courant="current" in drapeaux, prefere="preferred" in drapeaux))
        elif t.startswith("Enabled:"):
            e["actif"] = t.split(":", 1)[1].strip() == "yes"
        elif t.startswith("Position:"):
            x, _, y = t.split(":", 1)[1].strip().partition(",")
            e["position"] = (int(x or 0), int(y or 0)) if x.lstrip("-").isdigit() and y.lstrip("-").isdigit() else (0, 0)
        elif t.startswith("Transform:"):
            e["transform"] = t.split(":", 1)[1].strip()
        elif t.startswith("Scale:"):
            try:
                e["echelle"] = float(t.split(":", 1)[1])
            except ValueError:
                pass
    return ecrans


def ecrans_liste():
    code, sortie, erreur = lancer(["wlr-randr"])
    if code != 0:
        raise ErreurSysteme(erreur or "Les écrans ne sont visibles que dans une session Pontis.")
    return analyser_ecrans(sortie)


def mode_courant(ecran):
    return next((m for m in ecran["modes"] if m["courant"]), None)


def texte_mode(m):
    return f"{m['largeur']}×{m['hauteur']} à {m['hz']:.0f} Hz"


def reglage_actuel(ecran):
    """Les réglages d'un écran sous la forme acceptée par ecrans_appliquer."""
    m = mode_courant(ecran)
    return dict(actif=ecran["actif"], mode=f"{m['largeur']}x{m['hauteur']}@{m['hz']:.3f}" if m else None, echelle=ecran["echelle"],
                transform=ecran["transform"], position=list(ecran["position"]))


def taille_logique(ecran, reglage=None):
    """Taille de l'écran dans l'espace des coordonnées (résolution ÷ échelle, échangée si tournée de 90° ou 270°)."""
    r = reglage or reglage_actuel(ecran)
    m = next((m for m in ecran["modes"] if r["mode"] and f"{m['largeur']}x{m['hauteur']}@{m['hz']:.3f}" == r["mode"]), mode_courant(ecran))
    if not m:
        return 0, 0
    l, h = m["largeur"], m["hauteur"]
    if str(r["transform"]).endswith(("90", "270")):
        l, h = h, l
    return round(l / (r["echelle"] or 1)), round(h / (r["echelle"] or 1))


def position_relative(taille_ref, position_ref, taille_ecran, cote):
    """Coordonnées pour placer un écran à droite, à gauche, au-dessus ou en dessous d'un autre."""
    (rl, rh), (rx, ry), (l, h) = taille_ref, position_ref, taille_ecran
    return {"droite": (rx + rl, ry), "gauche": (rx - l, ry), "dessus": (rx, ry - h), "dessous": (rx, ry + rh)}[cote]


def arguments_ecrans(reglages, ecrans):
    """Arguments de wlr-randr pour {nom: réglage}. Tout est validé contre les écrans et modes réellement présents."""
    connus = {e["nom"]: e for e in ecrans}
    args = []
    for nom, r in reglages.items():
        if not NOM_ECRAN.match(nom) or nom not in connus:
            raise ErreurSysteme(f"Écran inconnu : {nom}")
        ecran = connus[nom]; args += ["--output", nom]
        if r.get("actif") is False:
            if not any(reglages.get(e["nom"], {}).get("actif", e["actif"]) is not False for e in ecrans):
                raise ErreurSysteme("Impossible d’éteindre le dernier écran allumé.")
            args.append("--off"); continue
        args.append("--on")
        if r.get("mode"):
            m = re.match(r"^(\d+)x(\d+)@([\d.]+)$", r["mode"])
            if not m or not any(x["largeur"] == int(m.group(1)) and x["hauteur"] == int(m.group(2)) and abs(x["hz"] - float(m.group(3))) < .01
                                for x in ecran["modes"]):
                raise ErreurSysteme(f"Mode non pris en charge par {nom}.")
            args += ["--mode", r["mode"] + "Hz" if not r["mode"].endswith("Hz") else r["mode"]]
        if r.get("echelle") is not None:
            if not 0.5 <= float(r["echelle"]) <= 3:
                raise ErreurSysteme("Échelle entre 0,5 et 3.")
            args += ["--scale", f"{float(r['echelle']):.2f}"]
        if r.get("transform") is not None:
            if r["transform"] not in TRANSFORMATIONS:
                raise ErreurSysteme("Rotation inconnue.")
            args += ["--transform", r["transform"]]
        if r.get("position") is not None:
            x, y = (int(v) for v in r["position"])
            if abs(x) > 100000 or abs(y) > 100000:
                raise ErreurSysteme("Position hors limites.")
            args += ["--pos", f"{x},{y}"]
    return args


def ecrans_appliquer(reglages):
    ecrans = ecrans_liste()
    args = arguments_ecrans(reglages, ecrans)
    if args:
        exiger(lancer(["wlr-randr", *args]), "Réglage de l’écran refusé.")


# ---------------- Réseau avancé (NetworkManager) ----------------
UUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")


def analyser_connexions(texte):
    """Sortie de `nmcli -t -f NAME,UUID,TYPE,DEVICE connection show` → [{nom, uuid, type, appareil, active}]."""
    resultat = []
    for ligne in texte.splitlines():
        c = separer_nmcli(ligne)
        if len(c) >= 4 and UUID.match(c[1]):
            type_ = {"802-11-wireless": "wifi", "802-3-ethernet": "câble"}.get(c[2], c[2])
            resultat.append(dict(nom=c[0], uuid=c[1], type=type_, appareil=c[3], active=bool(c[3])))
    return resultat


def connexions_liste():
    code, sortie, erreur = lancer(["nmcli", "-t", "-f", "NAME,UUID,TYPE,DEVICE", "connection", "show"])
    if code != 0:
        raise ErreurSysteme(erreur or "NetworkManager indisponible.")
    return analyser_connexions(sortie)


def valider_uuid(uuid):
    if not UUID.match(uuid or ""):
        raise ErreurSysteme("Connexion invalide.")
    return uuid


def ip_lire(uuid):
    """{methode, adresse, passerelle, dns} d'une connexion IPv4."""
    valider_uuid(uuid)
    code, sortie, erreur = lancer(["nmcli", "-g", "ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns", "connection", "show", uuid])
    if code != 0:
        raise ErreurSysteme(erreur or "Connexion introuvable.")
    v = (sortie.splitlines() + ["", "", "", ""])[:4]
    return dict(methode="manual" if v[0] == "manual" else "auto", adresse=v[1].split(",")[0].strip() if v[1] else "",
                passerelle=v[2].strip(), dns=[d.strip() for d in re.split(r"[,\s]+", v[3]) if d.strip()])


def ip_definir(uuid, methode, adresse="", passerelle="", dns=()):
    """Passe une connexion en IP automatique ou fixe. Adresse « 192.168.1.20/24 », DNS IPv4."""
    import ipaddress
    valider_uuid(uuid)
    if methode == "auto":
        commande = ["nmcli", "connection", "modify", uuid, "ipv4.method", "auto", "ipv4.addresses", "", "ipv4.gateway", "", "ipv4.dns", ""]
    elif methode == "manual":
        try:
            interface = ipaddress.IPv4Interface(adresse.strip())
            if "/" not in adresse:
                raise ValueError
            gw = str(ipaddress.IPv4Address(passerelle.strip())) if passerelle.strip() else ""
            serveurs = [str(ipaddress.IPv4Address(d.strip())) for d in dns if d.strip()]
        except ValueError:
            raise ErreurSysteme("Adresse invalide. Exemple : 192.168.1.20/24, passerelle 192.168.1.1, DNS 1.1.1.1.")
        if gw and ipaddress.IPv4Address(gw) not in interface.network:
            raise ErreurSysteme("La passerelle doit être dans le même réseau que l’adresse.")
        commande = ["nmcli", "connection", "modify", uuid, "ipv4.method", "manual", "ipv4.addresses", str(interface), "ipv4.gateway", gw,
                    "ipv4.dns", " ".join(serveurs)]
    else:
        raise ErreurSysteme("Méthode inconnue.")
    exiger(lancer(commande), "Réglage refusé par NetworkManager.")
    lancer(["nmcli", "connection", "up", uuid], delai=30)  # applique tout de suite si la connexion est active


def connexion_agir(action, uuid):
    """action : activer, desactiver, supprimer."""
    valider_uuid(uuid)
    verbe = {"activer": ["up"], "desactiver": ["down"], "supprimer": ["delete"]}.get(action)
    if not verbe:
        raise ErreurSysteme("Action inconnue.")
    exiger(lancer(["nmcli", "connection", *verbe, "uuid", uuid], delai=45), "Opération impossible.")


def vpn_importer(chemin):
    from pathlib import Path
    p = Path(chemin)
    type_ = {".conf": "wireguard", ".ovpn": "openvpn"}.get(p.suffix.lower())
    if not type_:
        raise ErreurSysteme("Formats acceptés : WireGuard (.conf) et OpenVPN (.ovpn).")
    if not p.is_file() or p.stat().st_size > 1_000_000:
        raise ErreurSysteme("Fichier introuvable ou trop gros.")
    exiger(lancer(["nmcli", "connection", "import", "type", type_, "file", str(p.resolve())]),
           "Import impossible. OpenVPN demande le paquet network-manager-openvpn.")


def wifi_masque_connecter(ssid, mot_de_passe=None):
    if not ssid or ssid.startswith("-") or len(ssid) > 32 or "\0" in ssid or "\n" in ssid:
        raise ErreurSysteme("Nom de réseau invalide.")
    exiger(lancer(["nmcli", "--ask", "--wait", "30", "dev", "wifi", "connect", ssid, "hidden", "yes"],
                  entree=(mot_de_passe + "\n") if mot_de_passe else "\n", delai=45),
           "Connexion impossible : nom ou mot de passe incorrect, ou réseau hors de portée.")


# ---------------- Luminosité et batterie (sysfs, logind) ----------------
RETROECLAIRAGE = "/sys/class/backlight"
ALIMENTATION = "/sys/class/power_supply"
NOM_RETROECLAIRAGE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
LUMINOSITE_MIN = 5  # jamais moins de 5 % : un écran noir est introuvable pour qui ne voit pas où appuyer


def _lire_entier(chemin):
    from pathlib import Path
    try:
        return int(Path(chemin).read_text().strip())
    except (OSError, ValueError):
        return None


def luminosite_lire(racine=RETROECLAIRAGE):
    """{nom, valeur, maximum, pourcent} du premier rétroéclairage, ou None (écran externe, machine virtuelle…)."""
    from pathlib import Path
    try:
        dossiers = sorted(Path(racine).iterdir())
    except OSError:
        return None
    for d in dossiers:
        valeur, maximum = _lire_entier(d / "brightness"), _lire_entier(d / "max_brightness")
        if valeur is not None and maximum and maximum > 0 and NOM_RETROECLAIRAGE.match(d.name):
            return dict(nom=d.name, valeur=valeur, maximum=maximum, pourcent=round(100 * valeur / maximum))
    return None


def luminosite_definir(pourcent, racine=RETROECLAIRAGE):
    """Règle la luminosité par logind (sans droits particuliers). Renvoie le pourcentage réellement appliqué."""
    if isinstance(pourcent, bool) or not isinstance(pourcent, (int, float)):
        raise ErreurSysteme("Luminosité invalide.")
    ecran = luminosite_lire(racine)
    if not ecran:
        raise ErreurSysteme("Cet écran n’a pas de réglage de luminosité.")
    pourcent = int(min(max(round(pourcent), LUMINOSITE_MIN), 100))
    valeur = max(1, round(ecran["maximum"] * pourcent / 100))
    exiger(lancer(["busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1/session/auto", "org.freedesktop.login1.Session",
                   "SetBrightness", "ssu", "backlight", ecran["nom"], str(valeur)]), "Réglage de la luminosité refusé.")
    return pourcent


def batterie_lire(racine=ALIMENTATION):
    """{pourcent, etat: charge|decharge|pleine|inconnu, secteur: bool} ou None s'il n'y a pas de batterie d'ordinateur."""
    from pathlib import Path
    try:
        dossiers = sorted(Path(racine).iterdir())
    except OSError:
        return None
    lire = lambda p: (p.read_text().strip() if p.exists() else "")
    batteries, secteur = [], False
    for d in dossiers:
        try:
            type_ = lire(d / "type")
            if type_ == "Mains":
                secteur = secteur or lire(d / "online") == "1"
            elif type_ == "Battery" and lire(d / "scope") != "Device":  # « Device » : souris, manette… pas l'ordinateur
                capacite = _lire_entier(d / "capacity")
                if capacite is not None:
                    batteries.append((min(max(capacite, 0), 100), lire(d / "status")))
        except OSError:
            continue
    if not batteries:
        return None
    pourcent = round(sum(b[0] for b in batteries) / len(batteries))
    statuts = {b[1] for b in batteries}
    etat = "decharge" if "Discharging" in statuts else "charge" if "Charging" in statuts else "pleine" if statuts <= {"Full", "Not charging"} else "inconnu"
    return dict(pourcent=pourcent, etat=etat, secteur=secteur)


def niveau_alerte(batterie, deja):
    """Décide s'il faut prévenir. `deja` est le dernier niveau annoncé (None, 15 ou 5). Renvoie (niveau_à_annoncer|None, nouveau_deja).
    On n'avertit qu'en décharge, une seule fois par seuil, et on repart de zéro dès que la batterie remonte ou se recharge."""
    if not batterie or batterie["etat"] != "decharge":
        return None, None
    p = batterie["pourcent"]
    niveau = 5 if p <= 5 else 15 if p <= 15 else None
    if niveau is None:
        return None, None
    if deja is not None and deja <= niveau:
        return None, deja
    return niveau, niveau
