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
# Le réseau peut arriver après le script : on attend que les noms se résolvent, puis on
# essaie un DNS public (cette machine est jetable) quand celui fourni par le Mac ne répond pas.
resout() { getent ahosts deb.debian.org >/dev/null 2>&1; }
attendre() { for _ in $(seq "$1"); do resout && return 0; sleep 2; done; return 1; }
echo "Connexion à Internet" > phase
if ! attendre 45; then
    echo "Le DNS du Mac ne répond pas, essai avec un DNS public."
    rm -f /etc/resolv.conf
    printf 'nameserver 9.9.9.9\nnameserver 1.1.1.1\n' > /etc/resolv.conf
    if ! attendre 15; then
        echo "ÉCHEC : la machine Linux n'a pas accès à Internet (VPN, pare-feu ou filtre sur le Mac ?)."
        ip -brief address || true
        ip route || true
        exit 1
    fi
fi
mkdir /src
tar --warning=no-unknown-keyword -xf sources.tar -C /src
echo "Construction de Pontis OS" > phase
bash /src/build.sh
echo "Vérification de l’image" > phase
(cd /src/out && sha256sum -c pontis-os-arm64.iso.sha256)
cp /src/out/pontis-os-arm64.iso* .
