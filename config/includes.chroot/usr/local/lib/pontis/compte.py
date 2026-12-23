"""Applique les choix de l'assistant au vrai compte : nom et avatar (AccountsService, sans mot de passe
pour son propre compte) et langue de session (environnement de labwc)."""
import os
from pathlib import Path

# La région choisie vaut aussi pour les dates, les nombres et la monnaie (sinon l'installateur les fige).
FORMATS = ("LC_TIME", "LC_NUMERIC", "LC_MONETARY", "LC_PAPER", "LC_MEASUREMENT")

# Langues générées dans l'image (voir config/hooks/normal/0100-pontis.hook.chroot).
LOCALES = ("fr_CH fr_FR fr_BE fr_CA fr_LU en_US en_GB en_IE en_CA de_DE de_CH de_AT de_BE de_LU de_IT it_IT it_CH "
           "es_ES es_MX es_US pt_PT pt_BR sv_SE ru_RU ja_JP zh_CN ko_KR ar_EG").split()
PAR_LANGUE = {"fr": "fr_FR", "en": "en_US", "de": "de_DE", "es": "es_ES", "it": "it_IT", "pt": "pt_PT",
              "sv": "sv_SE", "ru": "ru_RU", "ja": "ja_JP", "zh": "zh_CN", "ko": "ko_KR", "ar": "ar_EG"}


def locale_reelle(locale):
    """« ja_CH.UTF-8 » n'existe pas : on garde la langue et on prend son pays par défaut."""
    if not locale:
        return None
    nom = locale.split(".")[0]
    if nom not in LOCALES:
        nom = PAR_LANGUE.get(nom.split("_")[0])
    return f"{nom}.UTF-8" if nom else None


def ecrire_environnement(config, locale):
    """~/.config/labwc/environment : lu par labwc à l'ouverture de session ; les autres lignes sont gardées."""
    chemin = Path(config) / "labwc" / "environment"
    lignes = chemin.read_text().splitlines() if chemin.exists() else []
    lignes = [l for l in lignes if l.split("=")[0].strip() not in ("LANG", "LANGUAGE") + FORMATS]
    nom = locale.split(".")[0]
    lignes += [f"LANG={locale}", f"LANGUAGE={nom}:{nom.split('_')[0]}"]
    lignes += [f"{cle}={locale}" for cle in FORMATS]
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name("environment.tmp")
    tmp.write_text("\n".join(lignes) + "\n")
    os.replace(tmp, chemin)


def appliquer_compte(nom, image=None, bus=None):
    """Nom complet et photo du compte. Renvoie ce qui a été appliqué ; une erreur n'arrête rien."""
    from gi.repository import Gio, GLib
    faits = []
    service = "org.freedesktop.Accounts"
    try:
        bus = bus or Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

        def appeler(chemin, interface, methode, argument):
            return bus.call_sync(service, chemin, interface, methode, argument, None,
                                 Gio.DBusCallFlags.NONE, 5000, None)
        compte = appeler("/org/freedesktop/Accounts", service, "FindUserById",
                         GLib.Variant("(x)", (os.getuid(),))).unpack()[0]
    except GLib.Error:
        return faits
    nom = "".join(c for c in (nom or "") if c not in ",:=").strip()      # séparateurs de /etc/passwd
    for cle, methode, valeur in (("nom", "SetRealName", nom), ("photo", "SetIconFile", str(image or ""))):
        if valeur:
            try:
                appeler(compte, service + ".User", methode, GLib.Variant("(s)", (valeur,)))
                faits.append(cle)
            except GLib.Error:
                pass
    return faits
