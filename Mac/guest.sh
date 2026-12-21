#!/bin/bash
set -euo pipefail
mkdir -p /mnt/pontis
for attempt in {1..30}; do
    mount -t virtiofs pontis /mnt/pontis && break
    sleep 2
done
mountpoint -q /mnt/pontis || { poweroff; exit 1; }
cd /mnt/pontis
exec >construction.log 2>&1
finish() {
    result=$?
    echo "$result" > result
    sync
    systemctl poweroff
}
trap finish EXIT
test "$(dpkg --print-architecture)" = arm64
mkdir /src
tar -xf sources.tar -C /src
echo "Construction de Pontis OS" > phase
bash /src/build.sh
echo "Vérification de l’image" > phase
(cd /src/out && sha256sum -c pontis-os-arm64.iso.sha256)
cp /src/out/pontis-os-arm64.iso* .
