#!/bin/bash
# Démarre l'ISO dans QEMU/KVM, exécute invite.sh dans l'invité et prend des captures d'écran.
set -euo pipefail
iso=$1; invite=${2:-invite.sh}; ici=$(cd "$(dirname "$0")" && pwd); mkdir -p resultats; t=$(mktemp -d)
xorriso -osirrox on -indev "$iso" -extract /live "$t/live" >/dev/null 2>&1
noyau=$(ls "$t"/live/vmlinuz* | head -n1); initrd=$(ls "$t"/live/initrd* | head -n1)
{ cat "$ici/$invite"; echo; } > "$t/script.img"; truncate -s 1M "$t/script.img"

qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 12G -cdrom "$iso" \
  -kernel "$noyau" -initrd "$initrd" \
  -append 'boot=live components console=ttyS0 systemd.run="/usr/bin/systemd-run --no-block /bin/bash /dev/vda" systemd.run_success_action=none' \
  -drive file="$t/script.img",format=raw,if=virtio \
  -vga std -display none -nic user,model=virtio-net-pci \
  -serial file:resultats/console.log -monitor unix:"$t/mon",server,nowait &
q=$!
n=0
while kill -0 $q 2>/dev/null && [ $n -lt 40 ]; do
  sleep 45; n=$((n+1))
  python3 - "$t/mon" "$PWD/resultats/ecran-$(printf %02d $n).png" <<'PY' || true
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); time.sleep(0.3)
s.sendall(f"screendump {sys.argv[2]} -f png\n".encode()); time.sleep(1.5)
PY
  # Garde sous son nom la dernière capture prise pendant une étape « CAPTURE nom ».
  nom=$(grep -a "^=== CAPTURE" resultats/console.log | tail -n 1 | awk '{print $3}' || true)
  [ -z "$nom" ] || cp "resultats/ecran-$(printf %02d $n).png" "resultats/$nom.png" || true
  grep -a "=== " resultats/console.log | tail -n 1 || true
done
kill $q 2>/dev/null || true
grep -a -A200 "=== ETAPE journaux" resultats/console.log | tail -n 150 || tail -n 100 resultats/console.log
grep -aq "=== RESULTAT REUSSI ===" resultats/console.log
