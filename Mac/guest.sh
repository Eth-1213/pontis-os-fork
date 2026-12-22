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
# Le réseau peut arriver après le script : on attend un peu que les noms se résolvent, puis on
# essaie un DNS public (cette machine est jetable) quand celui fourni par le Mac ne répond pas.
resout() { timeout 3 getent ahosts deb.debian.org >/dev/null 2>&1; }
attendre() { for _ in $(seq "$1"); do resout && return 0; sleep 2; done; return 1; }
diagnostic() { ip -brief address || true; ip route || true; cat /etc/resolv.conf || true; }
echo "Connexion à Internet" > phase
diagnostic
if ! attendre 10; then
    echo "Le DNS du Mac ne répond pas, essai avec un DNS public."
    echo "Essai avec un autre DNS" > phase
    systemctl stop systemd-resolved-varlink.socket systemd-resolved-monitor.socket systemd-resolved 2>/dev/null || true
    rm -f /etc/resolv.conf
    printf 'nameserver 9.9.9.9\nnameserver 1.1.1.1\n' > /etc/resolv.conf
    if ! attendre 8; then
        if ip -4 route show default | grep -q .; then
            message="Linux est relié au Mac mais pas à Internet. Coupe le VPN ou le filtre réseau, puis réessaie."
        else
            message="Linux n’a reçu aucune adresse réseau du Mac. Vérifie le pare-feu et le VPN, puis réessaie."
        fi
        echo "ÉCHEC : $message"
        echo "$message" > erreur
        diagnostic
        exit 1
    fi
fi
mkdir /src
tar --warning=no-unknown-keyword -xf sources.tar -C /src
# Avancement estimé d'après les étapes que live-build écrit dans le journal : « pourcentage|étape ».
avancement() {
    awk 'function m(v,t) { if (v > p) { p = v; e = t } }
        BEGIN { p = 2; e = "Préparation des outils" }
        /Begin bootstrapping system/ { m(5, "Téléchargement du système de base") }
        /Bootstrap stage completed/ { m(15, "Système de base prêt") }
        /Begin installing packages/ { inst = 1; m(18, "Installation des logiciels") }
        inst && /^Setting up / { n++ }
        /Begin executing hooks/ { m(65, "Réglages de Pontis OS") }
        /Begin building root filesystem image/ { m(80, "Compression du système") }
        /Begin building binary iso image/ { m(93, "Création de l’ISO") }
        /Build completed successfully/ { m(97, "Image construite") }
        END { if (inst && p < 65) { k = n / 1800; if (k > 1) k = 1; if (18 + 46 * k > p) p = int(18 + 46 * k) }
              printf "%d|%s\n", p, e }' "$1"
}
suivre() {
    while :; do
        ligne=$(avancement construction.log)
        echo "${ligne%%|*}" > progres
        echo "${ligne#*|}" > phase
        sleep 3
    done
}
echo "Construction de Pontis OS" > phase
suivre &
suivi=$!
bash /src/build.sh
kill "$suivi" 2>/dev/null || true
wait "$suivi" 2>/dev/null || true
echo 98 > progres
echo "Vérification de l’image" > phase
(cd /src/out && sha256sum -c pontis-os-arm64.iso.sha256)
cp /src/out/pontis-os-arm64.iso* .
