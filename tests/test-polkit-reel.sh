#!/bin/bash
# Test de bout en bout contre un vrai polkitd. Nécessite root, polkitd, pkexec, dbus, xvfb, python3.12 + gi.
# Crée un utilisateur jetable « ptest » et le supprime à la fin. À lancer dans un conteneur/VM de test.
set -u
[ "$(id -u)" = 0 ] || { echo "SKIP : root requis"; exit 0; }
command -v pkexec >/dev/null && [ -x /usr/lib/polkit-1/polkitd ] || { echo "SKIP : polkit absent"; exit 0; }
ici=$(cd "$(dirname "$0")/.." && pwd); tmp=$(mktemp -d); chmod 755 "$tmp"
cp "$ici/config/includes.chroot/usr/local/bin/pontis-polkit" "$tmp/agent.py"; cp "$ici/tests/polkit-reel.py" "$tmp/"; chmod a+r "$tmp"/*
mkdir -p /run/dbus; pgrep -x dbus-daemon >/dev/null || dbus-daemon --system --fork
pgrep -x polkitd >/dev/null || { /usr/lib/polkit-1/polkitd --no-debug >/dev/null 2>&1 & sleep 2; }
id ptest >/dev/null 2>&1 || useradd -m ptest
echo 'ptest:motdepasse42' | chpasswd
echo 'polkit.addRule(function(a,s){ if (a.id=="org.freedesktop.policykit.exec" && s.user=="ptest") return polkit.Result.AUTH_SELF; });' > /etc/polkit-1/rules.d/49-ptest.rules
rc=0
for essai in motdepasse42:bon faux:mauvais; do
  mdp=${essai%%:*}; attendu=${essai##*:}
  sortie=$(su ptest -s /bin/bash -c "cd $tmp && dbus-run-session -- xvfb-run -a /usr/bin/python3.12 polkit-reel.py $tmp/agent.py $mdp $attendu" 2>&1 | grep "OK polkit\|ÉCHEC")
  echo "${sortie:-ÉCHEC (aucune sortie)}"; echo "$sortie" | grep -q "^OK" || rc=1
done
rm -f /etc/polkit-1/rules.d/49-ptest.rules; rm -rf "$tmp"; userdel -r ptest 2>/dev/null
exit $rc
