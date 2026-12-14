# Exécuté en root DANS la machine virtuelle : vérifie le système live et le bureau.
exec > /dev/ttyS0 2>&1
echecs=
echec() { echo "ECHEC : $*"; echecs=1; }
fin() {
  [ -z "$echecs" ] && echo "=== RESULTAT REUSSI ===" || echo "=== RESULTAT ECHEC ==="
  sync; sleep 3; systemctl poweroff --force --force
}
echo "=== ETAPE bureau ==="
# systemd.run remplace la cible de démarrage : relancer le démarrage normal.
systemctl start --no-block graphical.target
for i in $(seq 90); do id user >/dev/null 2>&1 && ls /run/user/$(id -u user)/wayland-? >/dev/null 2>&1 && break; sleep 5; done
uid=$(id -u user); rt=/run/user/$uid
socket=$(ls $rt/wayland-? 2>/dev/null | head -n1)
[ -n "$socket" ] || { echec "pas de session Wayland"
  systemctl list-jobs --no-legend; systemctl --failed --no-legend; loginctl list-sessions --no-legend
  journalctl -b --no-pager -u sddm -u live-config | tail -n 30
  journalctl -b --no-pager | grep -iE "sddm|kwin|plasma|autologin|pam_" | tail -n 30
  cat /etc/sddm.conf /etc/sddm.conf.d/*; sleep 50; fin; }
sleep 100
echo "=== CAPTURE bureau ==="
sleep 100

echo "=== ETAPE controles ==="
grep PRETTY_NAME /etc/os-release
for p in firefox-esr konqueror chromium; do
  dpkg-query -W -f='${Status}' $p 2>/dev/null | grep -q 'ok installed' && echec "navigateur installé : $p"
done
dpkg --audit
systemctl --failed --no-legend
grep -E "ColorScheme|LookAndFeel|Theme" /home/user/.config/kdeglobals
grep -cE "org.kde.plasma.(kickoff|icontasks|systemtray)" /home/user/.config/plasma-org.kde.plasma.desktop-appletsrc
[ -e /home/user/.config/pontis-habillage ] || echec "habillage non appliqué"

echo "=== ETAPE installateur ==="
env XDG_RUNTIME_DIR=$rt WAYLAND_DISPLAY=$socket QT_QPA_PLATFORM=wayland calamares -d > /tmp/calamares.log 2>&1 &
sleep 50
echo "=== CAPTURE installateur ==="
sleep 100
pgrep -x calamares >/dev/null || echec "l'installateur s'est arrêté"
grep -iE "ERROR|netinstall|FAILED" /tmp/calamares.log | head -n 40
grep -q "netinstall@logiciels" /tmp/calamares.log || echec "page des logiciels absente"
fin
