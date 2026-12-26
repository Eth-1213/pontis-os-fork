"""L'écran verrouillé : la même image que la page de connexion (sddm/themes/pontis/Main.qml), mêmes mesures.

Le verrou lui-même est le protocole Wayland ext-session-lock (gtk-session-lock) : si ce programme
plante, l'écran reste verrouillé, et pontis-verrouiller relance alors swaylock. Le mot de passe est
vérifié par PAM, avec le service « pontis-verrouiller » ; il n'est ni affiché, ni noté, ni passé à un programme.
"""
import configparser
import ctypes
import ctypes.util
import locale
import os
import pwd
import subprocess
import threading
import time
from pathlib import Path

from traductions_fichiers import langue

THEME = Path(__file__).resolve().parents[3] / "share/sddm/themes/pontis"

TEXTES = {code: texte.split("|") for code, texte in {
    "en": "Password|Wrong password|Caps Lock is on|Restart|Shut down",
    "fr": "Mot de passe|Mot de passe incorrect|Majuscules verrouillées|Redémarrer|Éteindre",
    "de": "Passwort|Falsches Passwort|Feststelltaste aktiv|Neu starten|Ausschalten",
    "it": "Password|Password errata|Blocco maiuscole attivo|Riavvia|Spegni",
    "es": "Contraseña|Contraseña incorrecta|Bloq Mayús activado|Reiniciar|Apagar",
    "pt": "Palavra-passe|Palavra-passe incorreta|Caps Lock ativado|Reiniciar|Desligar",
    "sv": "Lösenord|Fel lösenord|Caps Lock är på|Starta om|Stäng av",
    "ru": "Пароль|Неверный пароль|Включён Caps Lock|Перезагрузить|Выключить",
    "ja": "パスワード|パスワードが違います|Caps Lock がオンです|再起動|シャットダウン",
    "zh": "密码|密码错误|大写锁定已开启|重新启动|关机",
    "ko": "암호|암호가 틀렸습니다|Caps Lock이 켜져 있습니다|재시동|시스템 종료",
    "ar": "كلمة المرور|كلمة المرور خاطئة|مفتاح الأحرف الكبيرة مفعّل|إعادة التشغيل|إيقاف التشغيل",
}.items()}


def image_choisie(theme=THEME):
    """Les trois images du pont choisi, comme la page de connexion : fond, pont sans ciel, fond flouté."""
    lu = configparser.ConfigParser(interpolation=None)
    for nom in ("theme.conf", "theme.conf.user"):
        try:
            lu.read(theme / nom, encoding="utf-8")
        except (OSError, configparser.Error):
            pass
    pont = lu.get("General", "pont", fallback="londres")
    nuit = lu.get("General", "nuit", fallback="false") == "true"
    nom = pont + ("-nuit" if nuit else "")
    ponts = theme / "ponts"
    trio = (ponts / f"{nom}-fond.jpg", ponts / f"{nom}-devant.png", ponts / f"{nom}-flou.jpg")
    if nom != "londres" and "/" not in pont and all(p.is_file() for p in trio):
        return trio
    return theme / "fond.png", theme / "devant.png", theme / "flou.png"


class _Message(ctypes.Structure):
    _fields_ = [("style", ctypes.c_int), ("texte", ctypes.c_char_p)]


class _Reponse(ctypes.Structure):
    _fields_ = [("texte", ctypes.c_void_p), ("code", ctypes.c_int)]


_CONVERSATION = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.POINTER(_Message)),
                                 ctypes.POINTER(ctypes.POINTER(_Reponse)), ctypes.c_void_p)


class _Conversation(ctypes.Structure):
    _fields_ = [("conv", _CONVERSATION), ("donnees", ctypes.c_void_p)]


def mot_de_passe_juste(utilisateur, mot, service="pontis-verrouiller"):
    """PAM dit oui ou non. Toute erreur vaut « non »."""
    pam = ctypes.CDLL(ctypes.util.find_library("pam") or "libpam.so.0")
    libc = ctypes.CDLL(None)
    libc.calloc.restype, libc.calloc.argtypes = ctypes.c_void_p, [ctypes.c_size_t, ctypes.c_size_t]
    libc.strdup.restype, libc.strdup.argtypes = ctypes.c_void_p, [ctypes.c_char_p]
    secret = mot.encode()

    def repondre(nombre, messages, reponses, _donnees):
        bloc = libc.calloc(nombre, ctypes.sizeof(_Reponse))          # PAM libère lui-même
        if not bloc:
            return 5                                                   # PAM_BUF_ERR
        liste = ctypes.cast(bloc, ctypes.POINTER(_Reponse))
        for i in range(nombre):
            if messages[i].contents.style == 1:                        # PAM_PROMPT_ECHO_OFF
                liste[i].texte = libc.strdup(secret)
        reponses[0] = liste
        return 0

    conversation = _Conversation(_CONVERSATION(repondre), None)
    session = ctypes.c_void_p()
    pam.pam_start.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(_Conversation),
                              ctypes.POINTER(ctypes.c_void_p)]
    pam.pam_authenticate.argtypes = pam.pam_acct_mgmt.argtypes = [ctypes.c_void_p, ctypes.c_int]
    pam.pam_end.argtypes = [ctypes.c_void_p, ctypes.c_int]
    if pam.pam_start(service.encode(), utilisateur.encode(), ctypes.byref(conversation), ctypes.byref(session)):
        return False
    resultat = pam.pam_authenticate(session, 0)
    if resultat == 0:
        resultat = pam.pam_acct_mgmt(session, 0)
    pam.pam_end(session, resultat)
    return resultat == 0


def possible():
    """Vrai si l'on peut dessiner notre écran ; sinon pontis-verrouiller garde swaylock."""
    if not os.environ.get("WAYLAND_DISPLAY"):
        return False
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("GtkSessionLock", "0.1")
        from gi.repository import Gtk, GtkSessionLock
        import cairo  # noqa: F401
        return Gtk.init_check()[0] and GtkSessionLock.is_supported() and all(p.is_file() for p in image_choisie())
    except (ImportError, ValueError):
        return False


def lancer(verrouille):
    """Verrouille et attend le bon mot de passe. verrouille() est appelé quand l'écran est bien couvert.
    Retourne 0 après un déverrouillage, autre chose sinon."""
    import cairo
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GtkSessionLock", "0.1")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkSessionLock, Pango, PangoCairo

    try:
        locale.setlocale(locale.LC_TIME, "")
    except locale.Error:
        pass
    code = langue()
    t = TEXTES.get(code, TEXTES["en"])
    compte = pwd.getpwuid(os.getuid())
    utilisateur, nom = compte.pw_name, compte.pw_gecos.split(",")[0] or compte.pw_name
    fond, devant, flou = (GdkPixbuf.Pixbuf.new_from_file(str(p)) for p in image_choisie())
    etat = {"mot": "", "occupe": False, "erreur": "", "code": 1}
    fenetres, decors = {}, {}

    def redessiner():
        for f in fenetres.values():
            f.queue_draw()
        return True

    def texte(cr, mot, x, y, taille, graisse, centre=True, couleur=(1, 1, 1)):
        """y : le haut de la ligne. Retourne la largeur."""
        mise = PangoCairo.create_layout(cr)
        police = Pango.FontDescription("Inter")
        police.set_weight(graisse)
        police.set_absolute_size(taille * Pango.SCALE)
        mise.set_font_description(police)
        mise.set_text(mot, -1)
        largeur = mise.get_pixel_size()[0]
        cr.set_source_rgb(*couleur)
        cr.move_to(x - largeur / 2 if centre else x, y)
        PangoCairo.show_layout(cr, mise)
        return largeur

    def poser(cr, image, x, y, largeur, hauteur):
        cr.save()
        cr.translate(x, y)
        cr.scale(largeur / image.get_width(), hauteur / image.get_height())
        Gdk.cairo_set_source_pixbuf(cr, image, 0, 0)
        cr.get_source().set_extend(cairo.EXTEND_PAD)
        cr.rectangle(0, 0, image.get_width(), image.get_height())
        cr.fill()
        cr.restore()

    def decor(largeur, hauteur, echelle):
        """La photo, assombrie : faite une fois par taille d'écran."""
        cle = (largeur, hauteur, echelle)
        if cle not in decors:
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, largeur * echelle, hauteur * echelle)
            s.set_device_scale(echelle, echelle)
            cr = cairo.Context(s)
            k = max(largeur / 1920, hauteur / 1280)
            poser(cr, fond, (largeur - 1920 * k) / 2, 0, 1920 * k, fond.get_height() * k)
            cr.set_source_rgba(0, 0, 0, .30)
            cr.paint()
            decors[cle] = s
        return decors[cle]

    def pastille(cr, x, y, largeur, hauteur):
        r = hauteur / 2
        cr.new_sub_path()
        cr.arc(x + largeur - r, y + r, r, -1.5708, 1.5708)
        cr.arc(x + r, y + r, r, 1.5708, 4.7124)
        cr.close_path()

    def reflet(cr, x, y, largeur, hauteur):
        """Le fin trait de verre : la lumière entre en haut à gauche, ressort en bas à droite."""
        a, b = 1 / largeur, 1 / hauteur
        pas = 2 / (a * a + b * b)
        g = cairo.LinearGradient(x, y, x + a * pas, y + b * pas)
        for position, alpha in ((0, .67), (.375, .41), (.75, .05), (1.4, .05), (1.7, .23), (2, .39)):
            g.add_color_stop_rgba(position / 2, 1, 1, 1, alpha)
        pastille(cr, x + .65, y + .65, largeur - 1.3, hauteur - 1.3)
        cr.set_source(g)
        cr.set_line_width(1.2)
        cr.stroke()

    def dessiner(zone, cr):
        largeur, hauteur = zone.get_allocated_width(), zone.get_allocated_height()
        cr.set_source_surface(decor(largeur, hauteur, zone.get_scale_factor()), 0, 0)
        cr.paint()
        k = max(largeur / 1920, hauteur / 1280)
        gauche = (largeur - 1920 * k) / 2

        # date et heure sont le verre : la photo floutée, découpée à la forme des lettres
        s = min(k * 1.5, largeur / 700)
        maintenant = time.localtime()
        jour = time.strftime("%A, %B " if code == "en" else "%A ", maintenant)
        jour += str(maintenant.tm_mday) + ("" if code == "en" else time.strftime(" %B", maintenant))
        cr.push_group()
        for mot, base, taille in ((jour, 56, 28), (time.strftime("%H:%M", maintenant), 214, 188)):
            mise = PangoCairo.create_layout(cr)
            police = Pango.FontDescription("Inter Bold")
            police.set_absolute_size(taille * s * Pango.SCALE)
            mise.set_font_description(police)
            mise.set_text(mot, -1)
            cr.set_source_rgb(1, 1, 1)
            cr.move_to(largeur / 2 - mise.get_pixel_size()[0] / 2, base * s - mise.get_baseline() / Pango.SCALE)
            PangoCairo.show_layout(cr, mise)
        cr.set_operator(cairo.OPERATOR_IN)
        poser(cr, flou, gauche, 0, 1920 * k, fond.get_height() * k)
        cr.set_operator(cairo.OPERATOR_ATOP)
        cr.set_source_rgba(1, 1, 1, .66)
        cr.paint()
        cr.pop_group_to_source()
        cr.paint()
        poser(cr, devant, gauche, 0, 1920 * k, 515 * k)          # le pont passe devant l'heure

        # le reste, dessiné en 1280x800 puis mis à l'échelle
        e = min(largeur / 1280, hauteur / 800)
        cr.translate((largeur - 1280 * e) / 2, (hauteur - 800 * e) / 2)
        cr.scale(e, e)
        cr.set_source_rgb(0x2e / 255, 0xc4 / 255, 0xb6 / 255)
        cr.arc(640, 540, 44, 0, 6.2832)
        cr.fill()
        reflet(cr, 596, 496, 88, 88)
        texte(cr, nom[:1].upper(), 640, 516, 40, Pango.Weight.BOLD)
        texte(cr, nom, 640, 596, 26, Pango.Weight.SEMIBOLD)

        cr.save()                                                 # le champ : le verre dépoli
        pastille(cr, 500, 646, 280, 48)
        cr.clip()
        cr.identity_matrix()
        cr.scale(zone.get_scale_factor(), zone.get_scale_factor())
        poser(cr, flou, gauche, 0, 1920 * k, fond.get_height() * k)
        cr.set_source_rgba(1, 1, 1, .18)
        cr.paint()
        cr.restore()
        reflet(cr, 500, 646, 280, 48)
        if etat["mot"]:
            points = min(len(etat["mot"]), 18)
            cr.set_source_rgb(1, 1, 1)
            for i in range(points):
                cr.arc(529 + i * 11, 670, 4, 0, 6.2832)
                cr.fill()
            if not etat["occupe"]:
                cr.rectangle(524 + points * 11 + 2, 660, 1, 20)
                cr.fill()
        else:
            texte(cr, t[0], 524, 659, 17, Pango.Weight.NORMAL, False, (.92, .92, .92))
        cr.set_source_rgb(1, 1, 1)
        cr.arc(756, 670, 18, 0, 6.2832)
        cr.fill()
        cr.set_source_rgb(0, 0, 0)
        cr.set_line_width(3)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(752, 664)
        cr.line_to(761, 670)
        cr.line_to(752, 676)
        cr.stroke()

        majuscules = Gdk.Keymap.get_for_display(zone.get_display()).get_caps_lock_state()
        avis = etat["erreur"] or (t[2] if majuscules else "")
        if avis:
            texte(cr, avis, 640, 704, 15, Pango.Weight.SEMIBOLD)
        mesures = []
        for mot in t[3:]:
            mise = zone.create_pango_layout(mot)
            police = Pango.FontDescription("Inter")
            police.set_absolute_size(16 * Pango.SCALE)
            mise.set_font_description(police)
            mesures.append(mise.get_pixel_size()[0])
        x = 640 - (sum(mesures) + 44) / 2
        zone.boutons = []
        for mot, action, large in zip(t[3:], ("reboot", "poweroff"), mesures):
            texte(cr, mot, x, 752, 16, Pango.Weight.NORMAL, False)
            zone.boutons.append((x - 12, x + large + 12, action))
            x += large + 44
        return True

    def resultat(juste):
        etat["occupe"] = False
        etat["mot"] = ""
        if juste:
            etat["code"] = 0
            verrou.unlock_and_destroy()
            Gdk.Display.get_default().sync()
            Gtk.main_quit()
        else:
            etat["erreur"] = t[1]
            redessiner()
        return False

    def entrer():
        if etat["occupe"] or not etat["mot"]:
            return
        etat["occupe"], etat["erreur"] = True, ""
        mot = etat["mot"]

        def verifier():
            try:
                juste = mot_de_passe_juste(utilisateur, mot)
            except Exception:                 # quoi qu'il arrive : on reste verrouillé, et on peut réessayer
                juste = False
            GLib.idle_add(resultat, juste)
        threading.Thread(target=verifier, daemon=True).start()
        redessiner()

    saisie = Gtk.IMMulticontext()             # accents (touches mortes) et méthodes de saisie

    def ecrit(_contexte, morceau):
        if not etat["occupe"] and len(etat["mot"]) < 512:
            etat["mot"] += "".join(c for c in morceau if c.isprintable())
            etat["erreur"] = ""
            redessiner()
    saisie.connect("commit", ecrit)

    def touche(_f, ev):
        if etat["occupe"]:
            return True
        ctrl = ev.state & Gdk.ModifierType.CONTROL_MASK
        if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            entrer()
        elif ev.keyval == Gdk.KEY_Escape or (ctrl and ev.keyval in (Gdk.KEY_u, Gdk.KEY_BackSpace)):
            etat["mot"] = etat["erreur"] = ""
        elif ev.keyval == Gdk.KEY_BackSpace:
            etat["mot"] = etat["mot"][:-1]
        elif not saisie.filter_keypress(ev):
            return False
        redessiner()
        return True

    def clic(zone, ev):
        e = min(zone.get_allocated_width() / 1280, zone.get_allocated_height() / 800)
        x = (ev.x - (zone.get_allocated_width() - 1280 * e) / 2) / e
        y = (ev.y - (zone.get_allocated_height() - 800 * e) / 2) / e
        if (x - 756) ** 2 + (y - 670) ** 2 <= 20 ** 2:
            entrer()
        elif 740 <= y <= 786:
            for debut, fin, action in zone.boutons:
                if debut <= x <= fin:
                    subprocess.Popen(["systemctl", action])
        return True

    def couvrir(ecran):
        fenetre = Gtk.Window()
        zone = Gtk.DrawingArea()
        zone.boutons = []
        zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        zone.connect("draw", dessiner)
        zone.connect("button-press-event", clic)
        fenetre.add(zone)
        fenetre.connect("key-press-event", touche)
        fenetre.connect("key-release-event", lambda _f, ev: saisie.filter_keypress(ev) or redessiner())
        fenetre.connect("realize", lambda f: saisie.set_client_window(f.get_window()))
        verrou.new_surface(fenetre, ecran)
        fenetre.show_all()
        fenetres[ecran] = fenetre

    verrou = GtkSessionLock.prepare_lock()
    verrou.connect("locked", lambda _v: verrouille())
    verrou.connect("finished", lambda _v: Gtk.main_quit())        # refusé : un autre verrou est déjà là
    verrou.lock_lock()
    affichage = Gdk.Display.get_default()
    for i in range(affichage.get_n_monitors()):
        couvrir(affichage.get_monitor(i))
    affichage.connect("monitor-added", lambda _a, ecran: couvrir(ecran))
    affichage.connect("monitor-removed", lambda _a, ecran: fenetres.pop(ecran, None))
    saisie.focus_in()
    GLib.timeout_add_seconds(1, redessiner)
    Gtk.main()
    return etat["code"]
