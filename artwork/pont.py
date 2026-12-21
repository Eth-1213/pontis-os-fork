"""Fond d'écran « Pont » (assistant de bienvenue) : pont suspendu au crépuscule, palette Pulsar.
Usage : python3 artwork/pont.py  → config/includes.chroot/usr/share/wallpapers/Pontis/pont.png"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

L, H, K = 2880, 1800, 2            # taille finale, facteur de sur-échantillonnage
W, Ht = L * K, H * K
random.seed(7)

def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
HAUT, MILIEU, HORIZON = (10, 13, 40), (52, 62, 160), (255, 150, 140)
img = Image.new("RGB", (W, Ht))
px = ImageDraw.Draw(img)
hz = int(Ht * 0.66)                      # ligne d'horizon
for y in range(hz):
    t = y / hz
    c = mix(HAUT, MILIEU, t / 0.55) if t < 0.55 else mix(MILIEU, HORIZON, ((t - 0.55) / 0.45) ** 1.6)
    px.line([(0, y), (W, y)], fill=c)
# eau : reflet du ciel, plus sombre
for y in range(hz, Ht):
    t = (y - hz) / (Ht - hz)
    px.line([(0, y), (W, y)], fill=mix((120, 95, 150), (12, 15, 44), min(1, t * 1.3)))

# soleil / pulsar : halo doux + disque
halo = Image.new("RGBA", (W, Ht), (0, 0, 0, 0)); hd = ImageDraw.Draw(halo)
sx, sy, r = int(W * 0.68), hz - int(Ht * 0.05), int(Ht * 0.075)
for i in range(18, 0, -1):
    hd.ellipse([sx - r * i * 0.55, sy - r * i * 0.55, sx + r * i * 0.55, sy + r * i * 0.55], fill=(255, 190, 160, int(9 + 3 * (18 - i))))
halo = halo.filter(ImageFilter.GaussianBlur(Ht * 0.02)); img.paste(halo, (0, 0), halo)
px = ImageDraw.Draw(img)
px.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 236, 205))
# étoiles discrètes
for _ in range(160):
    x, y = random.randrange(W), random.randrange(int(hz * 0.55)); v = random.randint(120, 255)
    px.ellipse([x, y, x + random.choice((2, 3, 4)), y + random.choice((2, 3, 4))], fill=(v, v, 255))
# reflets sur l'eau
ref = Image.new("RGBA", (W, Ht), (0, 0, 0, 0)); rd = ImageDraw.Draw(ref)
for i in range(70):
    y = random.randint(hz + 10, Ht - 10); t = (y - hz) / (Ht - hz)
    w = int(random.uniform(0.02, 0.14) * W * (0.4 + t)); x = int(sx + random.gauss(0, W * 0.07 * (0.3 + t)))
    rd.rounded_rectangle([x - w // 2, y, x + w // 2, y + int(4 * K)], radius=6, fill=(255, 200, 170, int(150 * (1 - t * 0.6))))
ref = ref.filter(ImageFilter.GaussianBlur(3)); img.paste(ref, (0, 0), ref)

# pont suspendu (silhouette)
SIL = (9, 11, 32)
cal = Image.new("RGBA", (W, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(cal)
deck_y = hz - int(Ht * 0.035); e = 12 * K
t1, t2 = int(W * 0.24), int(W * 0.76); haut = int(Ht * 0.20)
d.rectangle([0, deck_y, W, deck_y + 2 * e], fill=SIL)              # tablier
d.rectangle([0, deck_y + 2 * e, W, deck_y + 3 * e], fill=(20, 24, 60))
for t in (t1, t2):                                                  # pylônes
    for dx in (-38 * K, 38 * K):
        d.rectangle([t + dx - 11 * K, haut, t + dx + 11 * K, deck_y + 2 * Ht // 100 + 90 * K], fill=SIL)
    for fr in (0.25, 0.55):
        yy = int(haut + (deck_y - haut) * fr); d.rectangle([t - 49 * K, yy, t + 49 * K, yy + 14 * K], fill=SIL)
    d.rectangle([t - 49 * K, haut - 8 * K, t + 49 * K, haut + 10 * K], fill=SIL)
def courbe(x0, y0, x1, y1, creux, n=260):
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + creux * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
def cable(x0, y0, x1, y1, creux):
    pts = courbe(x0, y0, x1, y1, creux); d.line(pts, fill=SIL, width=7 * K, joint="curve"); return pts
for dx in (-38 * K, 38 * K):   # câble principal : ancrage → pylône → pylône → ancrage
    a = cable(-50, deck_y - 30 * K, t1 + dx, haut + 10 * K, 0)
    m = cable(t1 + dx, haut + 10 * K, t2 + dx, haut + 10 * K, int(Ht * 0.17))
    cable(t2 + dx, haut + 10 * K, W + 50, deck_y - 30 * K, 0)
    for x, y in m[::4]:                                              # suspentes
        d.line([(x, y), (x, deck_y)], fill=SIL, width=3 * K)
    for x, y in (a + courbe(t2 + dx, haut + 10 * K, W + 50, deck_y - 30 * K, 0))[::10]:
        if y < deck_y - 6 * K: d.line([(x, y), (x, deck_y)], fill=SIL, width=2 * K)
# piles dans l'eau + leur reflet
for t in (t1, t2):
    for dx in (-38 * K, 38 * K):
        d.rectangle([t + dx - 14 * K, deck_y, t + dx + 14 * K, hz + int(Ht * 0.012)], fill=SIL)
img.paste(cal, (0, 0), cal)
miroir = cal.crop((0, deck_y - int(Ht * 0.25), W, deck_y + 3 * e)).transpose(Image.FLIP_TOP_BOTTOM)
miroir = miroir.filter(ImageFilter.GaussianBlur(5 * K)); alpha = miroir.split()[3].point(lambda v: int(v * 0.35)); miroir.putalpha(alpha)
img.paste(miroir, (0, hz + int(Ht * 0.012)), miroir)
# brume à l'horizon
brume = Image.new("RGBA", (W, Ht), (0, 0, 0, 0)); bd = ImageDraw.Draw(brume)
for i in range(60):
    y = hz - 40 * K + i * K; bd.line([(0, y), (W, y)], fill=(255, 170, 150, int(70 * math.sin(math.pi * i / 60) ** 2)))
img.paste(brume.filter(ImageFilter.GaussianBlur(6 * K)), (0, 0), brume.filter(ImageFilter.GaussianBlur(6 * K)))
img = img.resize((L, H), Image.LANCZOS)
sortie = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/share/wallpapers/Pontis/pont.png"
img.save(sortie, optimize=True); print(sortie, sortie.stat().st_size // 1024, "Ko")
