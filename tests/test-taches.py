#!/usr/bin/python3
"""Teste le gestionnaire de tâches Pontis. Lancer : xvfb-run -a python3 tests/test-taches.py"""
import importlib.machinery, importlib.util, os, signal, subprocess, sys, time
from pathlib import Path

chemin = Path(__file__).resolve().parent.parent / "config/includes.chroot/usr/local/bin/pontis-taches"
spec = importlib.util.spec_from_loader("t", importlib.machinery.SourceFileLoader("t", str(chemin)))
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)

# Lecture de /proc/PID/stat : nom avec espaces et parenthèses
stat = "1234 (mon (prog) x) S 1 1234 1234 0 -1 4194560 100 0 0 0 70 30 0 0 20 0 1 0 1000 1000000 500 18446744073709551615"
assert t.lire_stat(stat) == ("mon (prog) x", "S", 100)
assert t.total_cpu("cpu  100 0 50 800 50 0 0 0 0 0\ncpu0 50 0 25 400 25 0 0 0 0 0\ncpu1 50 0 25 400 25 0 0 0 0 0\n") == (150, 1000, 2)
assert t.memoire("MemTotal:  8000000 kB\nMemFree: 100 kB\nMemAvailable: 6000000 kB\n") == (2000000, 8000000)
assert t.taille(512) == "512 Ko" and t.taille(2048) == "2,0 Mo" and t.taille(3 * 1048576) == "3,0 Go"
assert t.pourcentages({1: ("a", "u", "R", 100, 0, "")}, {1: ("a", "u", "R", 150, 0, ""), 2: ("b", "u", "R", 5, 0, "")}, 1000, 4) == {1: 20.0}
assert t.pourcentages({}, {}, 0, 4) == {}

# Vrais processus
snap = t.instantane(); assert os.getpid() in snap and snap[os.getpid()][1] == t.utilisateur(os.getuid())
assert snap[os.getpid()][4] > 0
dormeur = subprocess.Popen(["sleep", "60"]); occupe = subprocess.Popen([sys.executable, "-c", "while True: pass"])
try:
    a, ta = t.instantane(), t.total_cpu(); time.sleep(1.0); b, tb = t.instantane(), t.total_cpu()
    cpu = t.pourcentages(a, b, tb[1] - ta[1], tb[2])
    assert cpu[occupe.pid] > 50, cpu[occupe.pid]          # une boucle occupe presque un cœur
    assert cpu[dormeur.pid] < 5
    # Fenêtre : le processus apparaît, on le filtre, on l'arrête
    Gtk, Gio, Taches = t.interface()
    app = Gtk.Application(application_id="org.pontis.TestTaches", flags=Gio.ApplicationFlags.NON_UNIQUE)
    fen = Taches(app); fen.actualiser()
    assert any(l[0] == dormeur.pid for l in fen.store) and "processus" in fen.resume.get_text()
    fen.recherche.set_text("sleep"); fen.filtre.refilter()
    assert all("sleep" in l[1].lower() for l in fen.tri) and len(fen.tri) >= 1
    # Arrêt : SIGTERM puis SIGKILL
    t.terminer(dormeur.pid); assert dormeur.wait(5) == -signal.SIGTERM
    t.terminer(occupe.pid, force=True); assert occupe.wait(5) == -signal.SIGKILL
    # Processus protégés
    for pid in (1, 0, os.getpid(), os.getppid()):
        try: t.terminer(pid); raise SystemExit(f"pid protégé accepté : {pid}")
        except PermissionError: pass
finally:
    for p in (dormeur, occupe):
        if p.poll() is None: p.kill()
print("Gestionnaire de tâches : OK")
