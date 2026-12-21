import importlib.machinery, importlib.util, os, tempfile
from pathlib import Path
rac = Path(__file__).resolve().parent.parent
l = importlib.machinery.SourceFileLoader("bv", str(rac / "config/includes.chroot/usr/local/bin/pontis-bienvenue"))
s = importlib.util.spec_from_loader("bv", l); b = importlib.util.module_from_spec(s); l.exec_module(b)
d = Path(tempfile.mkdtemp())
(d / "live").write_text("quiet boot=live components splash"); (d / "normal").write_text("quiet splash root=/dev/vda1")
assert b.en_session_live(d / "live") and not b.en_session_live(d / "normal") and not b.en_session_live(d / "absent")
cfg = d / "cfg"
assert b.doit_s_ouvrir(config=cfg, cmdline=d / "normal")            # premier démarrage installé
assert not b.doit_s_ouvrir(config=cfg, cmdline=d / "live")          # jamais dans la session live
assert b.doit_s_ouvrir(forcer=True, config=cfg, cmdline=d / "live")
b.marquer_fait(cfg)
assert not b.doit_s_ouvrir(config=cfg, cmdline=d / "normal")        # une seule fois
assert b.etape_suivante(0, -1) == 0 and b.etape_suivante(3) == 3 and b.etape_suivante(1) == 2
assert [b.barres_signal(x) for x in (0, 10, 30, 60, 100)] == [0, 1, 2, 3, 4]
assert len(b.conseils()) == 4
print("OK bienvenue (logique)")
os.environ["XDG_CONFIG_HOME"] = str(d / "x"); b.CONFIG = d / "x" / "pontis"
fen, Gtk = b.interface(0, plein_ecran=False, animer=False)
for _ in range(3):
    fen.aller(1)
assert fen.etape == 3 and fen.suite.get_label() == "Commencer"
fen.aller(-1); assert fen.etape == 2
print("OK bienvenue (interface)")
