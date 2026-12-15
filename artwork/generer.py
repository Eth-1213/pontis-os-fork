#!/usr/bin/env python3
"""Dessine l'habillage de Pontis OS (créations originales, GPL-3.0). Nécessite rsvg-convert."""
import pathlib, random, subprocess

R = pathlib.Path(__file__).resolve().parent.parent
I = R / "config/includes.chroot"
NUIT, BLEU, TURQ, OR = "#0b1430", "#1d3f72", "#2ec4b6", "#ffbf69"

def ecrire(chemin, texte):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte)

def svg(l, h, corps):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{l}" height="{h}" viewBox="0 0 {l} {h}">{corps}</svg>\n'

def png(source, sortie, l, h):
    sortie.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", "-w", str(l), "-h", str(h), "-o", str(sortie)],
                   input=source.encode(), check=True)

def pont(x, y, e, trait=14):
    """Pont suspendu : largeur 400*e, tablier à la hauteur y."""
    s = f'<g transform="translate({x},{y}) scale({e})" fill="none" stroke-linecap="round">'
    s += f'<path d="M0 0 Q50 -10 100 -130 Q200 40 300 -130 Q350 -10 400 0" stroke="{TURQ}" stroke-width="{trait*0.6}"/>'
    for px, haut in ((140, -68), (170, -52), (200, -45), (230, -52), (260, -68), (60, -48), (340, -48)):
        s += f'<path d="M{px} {haut} V0" stroke="{TURQ}" stroke-width="{trait*0.25}" opacity="0.7"/>'
    s += f'<path d="M100 -140 V55 M300 -140 V55" stroke="{OR}" stroke-width="{trait}"/>'
    s += f'<path d="M0 0 H400" stroke="#ffffff" stroke-width="{trait*0.8}"/>'
    return s + '</g>'

def paysage(l, h, titre=True):
    random.seed(7)
    c = (f'<defs><linearGradient id="c" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="{NUIT}"/><stop offset="0.68" stop-color="{BLEU}"/>'
         f'<stop offset="1" stop-color="{NUIT}"/></linearGradient></defs>'
         f'<rect width="{l}" height="{h}" fill="url(#c)"/>')
    for _ in range(140):
        c += (f'<circle cx="{random.uniform(0,l):.0f}" cy="{random.uniform(0,h*0.5):.0f}" '
              f'r="{random.uniform(0.5,1.8)*l/1920:.1f}" fill="#fff" opacity="{random.uniform(0.2,0.8):.2f}"/>')
    e = l / 800
    c += pont(l/2 - 200*e, h*0.70, e)
    for i in range(14):
        w = random.uniform(0.04, 0.16) * l
        c += (f'<rect x="{random.uniform(0,l-w):.0f}" y="{h*(0.79+i*0.014):.0f}" width="{w:.0f}" '
              f'height="{h*0.003:.1f}" rx="2" fill="{TURQ}" opacity="0.25"/>')
    if titre:
        c += (f'<text x="{l/2}" y="{h*0.22:.0f}" text-anchor="middle" font-family="DejaVu Sans" '
              f'font-size="{l*0.04:.0f}" fill="#fff" letter-spacing="{l*0.004:.0f}">PONTIS OS</text>')
    return svg(l, h, c)

logo = svg(128, 128, f'<rect x="4" y="4" width="120" height="120" rx="28" fill="{BLEU}"/>' + pont(14, 84, 0.25, 26))

# Fonds d'écran
W = I / "usr/share/wallpapers/Pontis"
for l, h in ((1920, 1080), (3840, 2160)):
    png(paysage(l, h, titre=False), W / f"contents/images/{l}x{h}.png", l, h)
ecrire(W / "metadata.json", '{"KPlugin": {"Id": "Pontis", "Name": "Pontis", "License": "GPL-3.0"}}\n')

# Démarrage : menu (ISO) et animation Plymouth
ecrire(R / "artwork/splash.svg", paysage(800, 600))
png(paysage(800, 600), R / "artwork/splash.png", 800, 600)
P = I / "usr/share/plymouth/themes/pontis"
png(logo, P / "logo.png", 192, 192)
png(svg(12, 12, '<circle cx="6" cy="6" r="6" fill="#fff"/>'), P / "point.png", 12, 12)

# Thème d'icônes (complète Breeze)
T = I / "usr/share/icons/Pontis"
ecrire(T / "index.theme", "[Icon Theme]\nName=Pontis\nComment=Icônes de Pontis OS\nInherits=breeze\n"
       "Directories=scalable/apps,scalable/places,scalable/mimetypes\n\n" + "".join(
       f"[scalable/{d}]\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\nContext={c}\n\n"
       for d, c in (("apps", "Applications"), ("places", "Places"), ("mimetypes", "MimeTypes"))))

def degrade(nom, haut, bas):
    return (f'<linearGradient id="{nom}" x1="0" y1="0" x2="0.35" y2="1">'
            f'<stop offset="0" stop-color="{haut}"/><stop offset="1" stop-color="{bas}"/></linearGradient>')

def trait(d, e=3):
    return (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{e}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')

# Symboles originaux, dessinés autour du centre (32, 26)
FENETRE = trait("M20 17 H44 V36 H20 Z M20 23 H44") + '<circle cx="24" cy="20" r="1.2" fill="#fff"/><circle cx="28" cy="20" r="1.2" fill="#fff"/>'
MSI = FENETRE + trait("M32 26 V32 M28.5 29.5 L32 33 L35.5 29.5", 2.4)
TELEPHONE = trait("M24 14 H40 V39 H24 Z M30 36 H34") + trait("M32 19 V29 M28 25.5 L32 29.5 L36 25.5", 2.6)
BOITE = trait("M32 14 L44 20 V33 L32 39 L20 33 V20 Z M20 20 L32 26 L44 20 M32 26 V39")
RUBAN = BOITE + trait("M26 17 L38 23 V28", 2.4)
COUCHES = trait("M32 14 L45 20 L32 26 L19 20 Z M19 27 L32 33 L45 27 M19 33 L32 39 L45 33")
CUBE = trait("M32 13 L44 20 V33 L32 40 L20 33 V20 Z") + '<path d="M32 19 L39 23 V30 L32 34 L25 30 V23 Z" fill="#fff" opacity="0.85"/>'
LECTURE = '<circle cx="32" cy="26" r="13" fill="none" stroke="#fff" stroke-width="3"/><path d="M28 19.5 L39 26 L28 32.5 Z" fill="#fff"/>'
DISQUE = '<circle cx="32" cy="26" r="13" fill="none" stroke="#fff" stroke-width="3"/><circle cx="32" cy="26" r="3.5" fill="none" stroke="#fff" stroke-width="2.5"/>' + trait("M24 22 Q26 18 30 17", 2)

def fichier(etiquette, haut, bas, symbole):
    return svg(64, 64, f'<defs>{degrade("f", haut, bas)}</defs>'
        '<rect x="11" y="6" width="44" height="56" rx="8" fill="#000" opacity="0.18"/>'
        '<path d="M17 3 H40 L54 17 V52 Q54 60 46 60 H17 Q9 60 9 52 V11 Q9 3 17 3 Z" fill="url(#f)"/>'
        '<path d="M40 3 L54 17 H45 Q40 17 40 12 Z" fill="#fff" opacity="0.45"/>'
        + symbole +
        '<rect x="14" y="43" width="35" height="12" rx="6" fill="#000" opacity="0.28"/>'
        f'<text x="31.5" y="52" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" '
        f'font-size="9" fill="#fff">{etiquette}</text>')

for etiquette, haut, bas, symbole, types in (
    ("EXE", "#4ea8f0", "#1d5396", FENETRE, ("application-x-ms-dos-executable", "application-x-msdownload",
                                           "application-vnd.microsoft.portable-executable")),
    ("MSI", "#6c8cf5", "#33389a", MSI, ("application-x-msi", "application-x-ms-installer")),
    ("APK", "#4fd08a", "#17754a", TELEPHONE, ("application-vnd.android.package-archive",)),
    ("DEB", "#f06a93", "#97244b", BOITE, ("application-vnd.debian.binary-package", "application-x-deb")),
    ("RPM", "#f59a5b", "#a5431b", RUBAN, ("application-x-rpm",)),
    ("ARCH", "#45c4e8", "#12678f", COUCHES, ("application-x-pontis-pacman",)),
    ("FLAT", "#9d8cf0", "#4a3c97", CUBE, ("application-vnd.flatpak", "application-vnd.flatpak.ref")),
    ("APP", "#f3c04d", "#98690d", LECTURE, ("application-vnd.appimage", "application-x-iso9660-appimage")),
    ("MAC", "#98a6bd", "#3d4a63", DISQUE, ("application-x-apple-diskimage", "application-x-pontis-macpkg")),
):
    for t in types:
        ecrire(T / f"scalable/mimetypes/{t}.svg", fichier(etiquette, haut, bas, symbole))

def tuile(haut, bas, contenu):
    return svg(64, 64, f'<defs>{degrade("t", haut, bas)}</defs>'
        '<rect x="4" y="6" width="56" height="56" rx="15" fill="#000" opacity="0.18"/>'
        '<rect x="4" y="3" width="56" height="56" rx="15" fill="url(#t)"/>'
        '<path d="M4 26 V18 Q4 3 19 3 H45 Q60 3 60 18 V26 Q32 18 4 26 Z" fill="#fff" opacity="0.10"/>'
        + contenu)

marque = tuile("#2c62a8", "#0f1d45", pont(10, 41, 0.11, 30))
ecrire(T / "scalable/apps/pontis.svg", marque)
ecrire(T / "scalable/apps/system-software-install.svg", tuile("#3fd6c6", "#14807c",
       trait("M32 14 V37 M22 29 L32 39 L42 29", 5) + trait("M18 48 H46", 5)))
ecrire(T / "scalable/apps/pontis-android.svg", tuile("#4fd08a", "#17754a",
       f'<g transform="translate(0,5)">{TELEPHONE}</g>'))
for nom in ("start-here", "start-here-kde", "start-here-kde-symbolic"):
    ecrire(T / f"scalable/places/{nom}.svg", marque)

def dossier(symbole=""):
    return svg(64, 64, f'<defs>{degrade("a", "#2f79b8", "#1d4a80")}{degrade("b", "#4fd8cb", "#2383a8")}</defs>'
        '<path d="M5 14 Q5 9 10 9 H24 L30 15 H54 Q59 15 59 20 V50 H5 Z" fill="url(#a)"/>'
        '<rect x="5" y="22" width="54" height="34" rx="6" fill="url(#b)"/>'
        '<path d="M11 23 H53" stroke="#fff" stroke-width="1.5" opacity="0.5"/>'
        + (f'<g transform="translate(16,23) scale(0.5)">{symbole}</g>' if symbole else ""))

def grand(d):
    return trait(d, 6)

for noms, symbole in (
    (("folder", "inode-directory"), ""),
    (("folder-documents",), grand("M18 8 H38 L48 18 V56 H18 Z M25 28 H41 M25 40 H41")),
    (("folder-download", "folder-downloads"), grand("M32 8 V40 M18 28 L32 42 L46 28 M16 54 H48")),
    (("folder-music", "folder-sound"), grand("M26 46 V14 L48 10 V42") +
        '<circle cx="19" cy="47" r="8" fill="#fff"/><circle cx="41" cy="43" r="8" fill="#fff"/>'),
    (("folder-pictures", "folder-images"), grand("M8 12 H56 V52 H8 Z M12 46 L26 30 L36 40 L44 33 L54 44")),
    (("folder-videos", "folder-video"), grand("M10 12 H54 V52 H10 Z") + '<path d="M26 22 L44 32 L26 42 Z" fill="#fff"/>'),
    (("user-home",), grand("M10 30 L32 10 L54 30 M17 27 V54 H47 V27")),
    (("user-desktop",), grand("M8 10 H56 V42 H8 Z M24 54 H40 M32 42 V54")),
):
    for n in noms:
        ecrire(T / f"scalable/places/{n}.svg", dossier(symbole))

def corbeille(pleine):
    papiers = ('<path d="M20 18 L27 7 L36 16 Z M31 17 L43 8 L47 18 Z" fill="#f4f6fb"/>' if pleine else "")
    return svg(64, 64, f'<defs>{degrade("c", "#8fa3c4", "#3d4a63")}</defs>' + papiers +
        '<path d="M14 18 H50 L46 56 Q45.5 60 41 60 H23 Q18.5 60 18 56 Z" fill="url(#c)"/>'
        '<rect x="10" y="14" width="44" height="7" rx="3.5" fill="#2f3b55"/>'
        + trait("M25 28 L26.5 50 M32 28 V50 M39 28 L37.5 50", 2.5))

ecrire(T / "scalable/places/user-trash.svg", corbeille(False))
ecrire(T / "scalable/places/user-trash-full.svg", corbeille(True))

# Planches d'aperçu
import base64
def image(chemin, x, y, l, h):
    d = base64.b64encode(chemin.read_bytes()).decode()
    mime = "svg+xml" if chemin.suffix == ".svg" else "png"
    return f'<image x="{x}" y="{y}" width="{l}" height="{h}" href="data:image/{mime};base64,{d}"/>'
m, a, pl = T / "scalable/mimetypes", T / "scalable/apps", T / "scalable/places"
rangees = (
    [m / f"application-{n}.svg" for n in ("x-ms-dos-executable", "x-msi", "vnd.android.package-archive",
        "vnd.debian.binary-package", "x-rpm", "x-pontis-pacman", "vnd.flatpak", "vnd.appimage", "x-apple-diskimage")],
    [pl / f"{n}.svg" for n in ("folder", "user-home", "user-desktop", "folder-documents", "folder-download",
        "folder-music", "folder-pictures", "folder-videos", "user-trash-full")],
    [a / f"{n}.svg" for n in ("pontis", "system-software-install", "pontis-android")],
)
c = '<rect width="1000" height="400" fill="#e9ecf3"/>'
for y, rangee in zip((30, 160, 290), rangees):
    for i, chemin in enumerate(rangee):
        c += image(chemin, 20 + i * 108, y, 96, 96)
png(svg(1000, 400, c), R / "artwork/apercu.png", 1000, 400)

# Identité du bureau : couleurs, thème global, disposition, écran d'ouverture, terminal
def rvb(h): return ",".join(str(int(h[i:i+2], 16)) for i in (1, 3, 5))
TEXTE, GRIS, ROUGE, VERT = "#e8eef9", "#93a1bd", "#ff6b6b", "#59d98e"

def groupe(nom, fond, alt, texte=TEXTE, gris=GRIS, lien=TURQ):
    return (f"[{nom}]\nBackgroundNormal={rvb(fond)}\nBackgroundAlternate={rvb(alt)}\n"
            f"DecorationFocus={rvb(TURQ)}\nDecorationHover={rvb(TURQ)}\nForegroundNormal={rvb(texte)}\n"
            f"ForegroundActive={rvb(lien)}\nForegroundInactive={rvb(gris)}\nForegroundLink={rvb(lien)}\n"
            f"ForegroundVisited={rvb('#a99bff')}\nForegroundNegative={rvb(ROUGE)}\n"
            f"ForegroundNeutral={rvb(OR)}\nForegroundPositive={rvb(VERT)}\n\n")

ecrire(I / "usr/share/color-schemes/Pontis.colors",
       "[General]\nName=Pontis\nColorScheme=Pontis\n\n"
       + groupe("Colors:View", "#0e1830", "#13203c")
       + groupe("Colors:Window", "#14213d", "#1a294a")
       + groupe("Colors:Button", "#1e2f55", "#263a66")
       + groupe("Colors:Selection", TURQ, "#259e93", NUIT)
       + groupe("Colors:Tooltip", "#1a294a", "#14213d")
       + groupe("Colors:Header", "#101b35", "#14213d")
       + groupe("Colors:Complementary", "#101b35", "#14213d")
       + f"[WM]\nactiveBackground={rvb('#101b35')}\nactiveForeground={rvb(TEXTE)}\n"
         f"inactiveBackground={rvb('#14213d')}\ninactiveForeground={rvb(GRIS)}\n")

# Variante claire
enc, gr, li = "#14213d", "#5b6b8a", "#12877c"
def clair(nom, fond, alt, texte=enc): return groupe(nom, fond, alt, texte, gr, li)
ecrire(I / "usr/share/color-schemes/PontisClair.colors",
       "[General]\nName=Pontis clair\nColorScheme=PontisClair\n\n"
       + clair("Colors:View", "#ffffff", "#f1f5fa")
       + clair("Colors:Window", "#eef2f8", "#e4eaf3")
       + clair("Colors:Button", "#dfe7f2", "#d2dcea")
       + clair("Colors:Selection", TURQ, "#259e93", NUIT)
       + clair("Colors:Tooltip", "#14213d", "#1a294a", "#e8eef9")
       + clair("Colors:Header", "#e4eaf3", "#eef2f8")
       + clair("Colors:Complementary", "#14213d", "#1a294a", "#e8eef9")
       + f"[WM]\nactiveBackground={rvb('#e4eaf3')}\nactiveForeground={rvb(enc)}\n"
         f"inactiveBackground={rvb('#eef2f8')}\ninactiveForeground={rvb(gr)}\n")

L = I / "usr/share/plasma/look-and-feel/org.pontis.desktop"
ecrire(L / "metadata.json", '''{
 "KPlugin": {"Id": "org.pontis.desktop", "Name": "Pontis", "Description": "Thème de Pontis OS", "License": "GPL-3.0"},
 "KPackageStructure": "Plasma/LookAndFeel",
 "X-Plasma-APIVersion": "2"
}
''')
ecrire(L / "contents/defaults", """[kdeglobals][KDE]
widgetStyle=Breeze

[kdeglobals][General]
ColorScheme=Pontis

[kdeglobals][Icons]
Theme=Pontis

[plasmarc][Theme]
name=default

[kcminputrc][Mouse]
cursorTheme=breeze_cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.breeze
theme=Breeze

[ksplashrc][KSplash]
Theme=org.pontis.desktop

[Wallpaper]
Image=Pontis
""")
# Barre fine en haut (menu, heure, état) et quai flottant en bas.
ecrire(L / "contents/layouts/org.kde.plasma.desktop-layout.js", """var haut = new Panel;
haut.location = "top";
haut.height = 32;
haut.floating = false;
haut.addWidget("org.kde.plasma.kickoff");
haut.addWidget("org.kde.plasma.panelspacer");
haut.addWidget("org.kde.plasma.digitalclock");
haut.addWidget("org.kde.plasma.panelspacer");
haut.addWidget("org.kde.plasma.systemtray");

var quai = new Panel;
quai.location = "bottom";
quai.height = 54;
quai.lengthMode = "fit";
quai.alignment = "center";
quai.floating = true;
quai.hiding = "dodgewindows";
var taches = quai.addWidget("org.kde.plasma.icontasks");
taches.currentConfigGroup = ["General"];
taches.writeConfig("launchers", ["applications:org.kde.dolphin.desktop",
    "applications:pontis-hub.desktop", "applications:org.kde.discover.desktop", "applications:pontis-android.desktop",
    "applications:org.kde.konsole.desktop", "applications:systemsettings.desktop"]);

var bureaux = desktops();
for (var i = 0; i < bureaux.length; i++) {
    bureaux[i].wallpaperPlugin = "org.kde.image";
    bureaux[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    bureaux[i].writeConfig("Image", "file:///usr/share/wallpapers/Pontis/");
}
""")
ecrire(L / "contents/splash/Splash.qml", f"""import QtQuick

Rectangle {{
    id: fond
    color: "{NUIT}"
    property int stage
    Column {{
        anchors.centerIn: parent
        spacing: 28
        Image {{
            anchors.horizontalCenter: parent.horizontalCenter
            source: "logo.png"
            width: 160; height: 160
        }}
        Rectangle {{
            anchors.horizontalCenter: parent.horizontalCenter
            width: 240; height: 6; radius: 3
            color: "{BLEU}"
            Rectangle {{
                height: parent.height; radius: 3
                width: parent.width * Math.min(fond.stage, 6) / 6
                color: "{TURQ}"
                Behavior on width {{ NumberAnimation {{ duration: 300 }} }}
            }}
        }}
    }}
}}
""")
png(logo, L / "contents/splash/logo.png", 320, 320)

K = I / "usr/share/konsole"
fond = "".join(f"[{n}]\nColor={rvb('#0e1830')}\n\n" for n in ("Background", "BackgroundIntense"))
texte = "".join(f"[{n}]\nColor={rvb(TEXTE)}\n\n" for n in ("Foreground", "ForegroundIntense"))
teintes = ["#1e2f55", ROUGE, VERT, OR, "#5aa9ff", "#a99bff", TURQ, TEXTE]
couleurs = "".join(f"[Color{i}{s}]\nColor={rvb(c)}\n\n" for i, c in enumerate(teintes) for s in ("", "Intense"))
ecrire(K / "Pontis.colorscheme", fond + texte + couleurs + "[General]\nDescription=Pontis\n")
ecrire(K / "Pontis.profile", "[Appearance]\nColorScheme=Pontis\n\n[General]\nName=Pontis\nParent=FALLBACK/\n")
