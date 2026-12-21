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
