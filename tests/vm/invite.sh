# Exécuté en root DANS la machine virtuelle : démarre Android comme le ferait l'utilisateur.
exec > /dev/ttyS0 2>&1
set -x
etape() { echo "=== ETAPE $* ==="; }
fin() {
  etape "journaux"
  tail -n 60 /var/lib/waydroid/waydroid.log
  tail -n 30 /tmp/session.log
  timeout 20 waydroid logcat 2>&1 | grep -E "FATAL|SIGSEGV|SIGABRT|avc:|SurfaceFlinger|gralloc|EGL" | tail -n 60
  dmesg | grep -iE "binder|lxc|waydroid|oom|apparmor=\"DENIED" | tail -n 30
  echo "=== RESULTAT $1 ==="
  sync; sleep 3; systemctl poweroff --force --force
}

systemctl start --no-block graphical.target
etape "systeme"
for i in $(seq 60); do id user >/dev/null 2>&1 && break; sleep 5; done
uname -r; systemd-detect-virt; free -h; df -h /var/lib; lsmod | grep -i binder; ls /dev/binder* /dev/binderfs

etape "reseau"
for i in $(seq 60); do wget -q --spider https://ota.waydro.id/system && break; sleep 5; done

etape "bureau"
uid=$(id -u user); rt=/run/user/$uid
for i in $(seq 60); do ls $rt/wayland-? >/dev/null 2>&1 && break; sleep 5; done
loginctl list-sessions --no-legend
socket=$(ls $rt/wayland-? 2>/dev/null | head -n1); socket=${socket##*/}
[ -n "$socket" ] || fin "ECHEC pas de session Wayland"
comme_user() { runuser -u user -- env HOME=/home/user XDG_RUNTIME_DIR=$rt WAYLAND_DISPLAY=$socket \
  XDG_SESSION_TYPE=wayland DBUS_SESSION_BUS_ADDRESS=unix:path=$rt/bus "$@"; }

etape "preparation"
/usr/local/bin/pontis-android-config || fin "ECHEC preparation"
cat /var/lib/waydroid/waydroid.cfg

etape "session"
comme_user waydroid session start > /tmp/session.log 2>&1 &
pret=
for i in $(seq 80); do
  if comme_user timeout 8 waydroid app list 2>/dev/null | grep -q packageName; then pret=1; break; fi
  sleep 5
done
comme_user waydroid status
[ -n "$pret" ] || fin "ECHEC Android ne demarre pas"

etape "apk"
wget -q -O /home/user/test.apk https://f-droid.org/F-Droid.apk; chown user /home/user/test.apk
comme_user waydroid app install /home/user/test.apk
sleep 40
comme_user timeout 20 waydroid app list | grep -q org.fdroid.fdroid || fin "ECHEC apk non installee"
comme_user waydroid app launch org.fdroid.fdroid; sleep 45
fin "REUSSI"
exit
