import sys
from pathlib import Path
rac = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(rac / "config/includes.chroot/usr/local/lib/pontis"))
import ecriture
from glyphes_manuscrit import GLYPHES

# toutes les lettres des salutations existent
import importlib.machinery, importlib.util
l = importlib.machinery.SourceFileLoader("bv", str(rac / "config/includes.chroot/usr/local/bin/pontis-bienvenue"))
s = importlib.util.spec_from_loader("bv", l); b = importlib.util.module_from_spec(s); l.exec_module(b)
for mot in b.SALUTS:
    assert mot in GLYPHES or all(c in GLYPHES for c in mot), mot
    m = ecriture.Mot(mot)
    assert m.traits and m.largeur > 1 and m.total > 3, mot
# les salutations latines utilisent les lettres rondes, les autres les tracés d'origine
import cairo
assert all(ecriture.Mot(m).rond for m in ["hello", "bonjour", "hola", "hallo", "ciao", "olá", "hej"])
assert not ecriture.Mot("привет").rond and not ecriture.Mot("你好").rond
for mot in b.SALUTS:          # chaque mot laisse bien une trace
    image = cairo.ImageSurface(cairo.FORMAT_ARGB32, 900, 260)
    ecriture.dessiner(cairo.Context(image), ecriture.Mot(mot), 0, 1, 40, 450, 130); image.flush()
    assert any(bytes(image.get_data())[3::4]), mot
# tracé progressif : de plus en plus long, rien avant 0, tout à 1
m = ecriture.Mot("bonjour")
n = [sum(len(p) for p in m.morceaux(0, x / 10)) for x in range(0, 11)]
assert n == sorted(n) and n[0] <= 1 and n[-1] >= sum(len(t) for t in m.traits) - len(m.traits)
assert m.morceaux(0.5, 0.5) == [] or len(m.morceaux(0.5, 0.5)) <= 1
# chronologie : écrit, tenu, effacé, puis invisible
assert ecriture.phase(-0.1) is None
d, f = ecriture.phase(0.0); assert d == 0 and f == 0
d, f = ecriture.phase(0.6); assert d == 0 and 0 < f < 1
assert ecriture.phase(2.0) == (0.0, 1.0)
d, f = ecriture.phase(3.7); assert 0 < d < 1 and f == 1
assert ecriture.phase(4.1) is None
print("OK ecriture")
