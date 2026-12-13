#!/usr/bin/env python3
"""Dessine l'habillage de Passerelle OS (créations originales, GPL-3.0). Nécessite rsvg-convert."""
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
              f'font-size="{l*0.04:.0f}" fill="#fff" letter-spacing="{l*0.004:.0f}">PASSERELLE OS</text>')
    return svg(l, h, c)

logo = svg(128, 128, f'<rect x="4" y="4" width="120" height="120" rx="28" fill="{BLEU}"/>' + pont(14, 84, 0.25, 26))

# Fonds d'écran
W = I / "usr/share/wallpapers/Passerelle"
for l, h in ((1920, 1080), (3840, 2160)):
    png(paysage(l, h, titre=False), W / f"contents/images/{l}x{h}.png", l, h)
ecrire(W / "metadata.json", '{"KPlugin": {"Id": "Passerelle", "Name": "Passerelle", "License": "GPL-3.0"}}\n')

# Démarrage : menu (ISO) et animation Plymouth
ecrire(R / "artwork/splash.svg", paysage(800, 600))
png(paysage(800, 600), R / "artwork/splash.png", 800, 600)
P = I / "usr/share/plymouth/themes/passerelle"
png(logo, P / "logo.png", 192, 192)
png(svg(12, 12, '<circle cx="6" cy="6" r="6" fill="#fff"/>'), P / "point.png", 12, 12)

# Thème d'icônes (complète Breeze)
T = I / "usr/share/icons/Passerelle"
ecrire(T / "index.theme", "[Icon Theme]\nName=Passerelle\nComment=Icônes de Passerelle OS\nInherits=breeze\n"
       "Directories=scalable/apps,scalable/places,scalable/mimetypes\n\n" + "".join(
       f"[scalable/{d}]\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\nContext={c}\n\n"
       for d, c in (("apps", "Applications"), ("places", "Places"), ("mimetypes", "MimeTypes"))))
for nom in ("passerelle", "system-software-install"):
    ecrire(T / f"scalable/apps/{nom}.svg", logo)
for nom in ("start-here", "start-here-kde", "start-here-kde-symbolic"):
    ecrire(T / f"scalable/places/{nom}.svg", logo)

def fichier(etiquette, couleur):
    return svg(64, 64,
        '<path d="M12 4 H40 L54 18 V60 H12 Z" fill="#f4f6fb" stroke="#7b86a3" stroke-width="2"/>'
        '<path d="M40 4 V18 H54" fill="none" stroke="#7b86a3" stroke-width="2"/>'
        + pont(17, 29, 0.08, 30) +
        f'<rect x="6" y="36" width="52" height="18" rx="4" fill="{couleur}"/>'
        f'<text x="32" y="49.5" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" '
        f'font-size="12" fill="#fff">{etiquette}</text>')

for etiquette, couleur, types in (
    ("EXE", "#2563a8", ("application-x-ms-dos-executable", "application-x-msdownload",
                        "application-vnd.microsoft.portable-executable")),
    ("MSI", "#2563a8", ("application-x-msi", "application-x-ms-installer")),
    ("APK", "#2e8b57", ("application-vnd.android.package-archive",)),
    ("DEB", "#b23a5e", ("application-vnd.debian.binary-package", "application-x-deb")),
    ("RPM", "#a84b2a", ("application-x-rpm",)),
    ("ARCH", "#1c7ea6", ("application-x-passerelle-pacman",)),
    ("FLAT", "#5b4fa0", ("application-vnd.flatpak", "application-vnd.flatpak.ref")),
    ("APP", "#8a6d1d", ("application-vnd.appimage", "application-x-iso9660-appimage")),
    ("MAC", "#4a5568", ("application-x-apple-diskimage", "application-x-passerelle-macpkg")),
):
    for t in types:
        ecrire(T / f"scalable/mimetypes/{t}.svg", fichier(etiquette, couleur))

# Planche d'aperçu
import base64
def image(chemin, x, y, l, h):
    d = base64.b64encode(chemin.read_bytes()).decode()
    mime = "svg+xml" if chemin.suffix == ".svg" else "png"
    return f'<image x="{x}" y="{y}" width="{l}" height="{h}" href="data:image/{mime};base64,{d}"/>'
c = '<rect width="1000" height="760" fill="#e9ecf3"/>' + image(R / "artwork/splash.png", 100, 20, 800, 600)
noms = ["ms-dos-executable", "vnd.android.package-archive", "vnd.debian.binary-package", "rpm", "apple-diskimage"]
chemins = [next((T / "scalable/mimetypes").glob(f"application-*{n}.svg")) for n in noms]
for i, p in enumerate([T / "scalable/apps/passerelle.svg"] + chemins):
    c += image(p, 130 + i * 130, 640, 96, 96)
png(svg(1000, 760, c), R / "artwork/apercu.png", 1000, 760)
