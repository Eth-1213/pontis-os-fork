# Pontis Update

Dans Apps ou QuickSearch, ouvrir **Mises à jour Pontis**. Choisir Stable, Beta ou Developer puis rechercher. La recherche télécharge en arrière-plan le paquet Pulsar complet si sa version Debian est supérieure à celle installée. Confirmer pour installer puis redémarrer. Le changement de canal ne rétrograde pas le bureau.

Le bouton de restauration réinstalle le dernier paquet Pulsar conservé localement. Il ne restaure ni Debian, ni les données, ni les applications. Les configurations labwc modifiées sont conservées par dpkg. Créer un instantané de la VM avant les essais. Une interruption de dpkg peut nécessiter une réparation manuelle.

Les boutons Debian et Flatpak lancent séparément les mises à jour disponibles après confirmation. Debian utilise apt-get upgrade sans suppression. Ces opérations restent disponibles sans clé Pontis.

## Préparer les publications

Une image construite sans clé ne peut recevoir aucune mise à jour Pulsar. Sur une machine de publication fiable, créer une seule fois une clé RSA protégée et sauvegarder la clé privée hors du dépôt.

```sh
openssl genrsa -aes256 -out "$HOME/pontis-private.pem" 3072
openssl rsa -in "$HOME/pontis-private.pem" -pubout -out config/includes.chroot/etc/pontis/update.pem
```

Inclure uniquement update.pem dans le dépôt avant de construire l’ISO. Pour les installations antérieures à Pontis Update, utiliser la nouvelle ISO. Les mises à jour ciblent les scripts du bureau, QuickSearch, le programme de mise à jour, les ressources et la configuration listés dans tools/pulsar-package. Garder les dépendances compatibles avec l’image de départ.

Depuis la racine du dépôt, avec un numéro de version croissant et un répertoire de sortie dédié, par exemple pour Beta, exécuter les commandes suivantes.

```sh
export PONTIS_SIGNING_KEY="$HOME/pontis-private.pem"
bash tools/pulsar-package /tmp/pulsar-beta beta 1.5-2
gh release create updates-beta --prerelease --title "Pulsar Beta" --notes "Canal Beta" /tmp/pulsar-beta/{pulsar.deb,manifest.sig,manifest}
```

Pour les publications suivantes, utiliser `gh release upload updates-beta /tmp/pulsar-beta/{pulsar.deb,manifest.sig,manifest} --clobber`. Adapter beta et le tag pour stable ou developer. Les trois fichiers doivent être accessibles publiquement sur Eth-1213/pontis-os-fork. Le client vérifie le manifeste signé, son canal, la version et le SHA-256 du paquet avant installation. Pendant un remplacement incomplet, relancer la recherche après publication.

## MacBook Air M4

1. Sur le Mac, [télécharger le projet](https://github.com/Eth-1213/pontis-os-fork/archive/refs/heads/design/pulsar.zip), décompresser le ZIP puis double-cliquer sur **Pontis.command**. Garder le fichier dans son dossier. Si macOS bloque le script, vérifier sa provenance et consulter Réglages Système → Confidentialité et sécurité.
2. Si nécessaire, installer Docker Desktop pour Apple Silicon, terminer son premier démarrage et relancer Pontis.command. Prévoir environ 30 Go libres pour la construction. Le lanceur exécute live-build en mode privilégié dans la VM Linux de Docker Desktop. Utiliser uniquement des sources de confiance. Le volume pontis-trixie-arm64-cache conserve les paquets. Le journal et l’ISO vérifiée apparaissent dans Téléchargements/Pontis, dans un nouveau dossier par construction. Télécharger à nouveau le ZIP pour changer de version.
3. Dans [UTM](https://mac.getutm.app/), créer une VM avec **Virtualiser → Linux**, architecture ARM64 (aarch64), démarrage UEFI et image **pontis-os-arm64.iso**. Utiliser le moteur QEMU avec virtualisation matérielle. Laisser désactivée l’option de démarrage direct par noyau Linux.
4. Commencer avec 4 cœurs, 4 à 6 Go de mémoire, un disque virtuel de 40 Go, un affichage VirtIO et le réseau partagé. En cas d’écran noir, essayer l’affichage VirtIO sans accélération 3D.
5. Tester le bureau en session live. Pour conserver les changements, installer sur le disque virtuel de cette nouvelle VM, éjecter l’ISO virtuelle puis redémarrer.

Une ancienne VM x86-64 ne peut pas changer d’architecture par une mise à jour Pulsar. Conserver son disque et copier les documents utiles avant de la supprimer. Cette image vise la virtualisation sur Apple Silicon. Elle ne prend pas en charge le démarrage direct sur le matériel Apple, les exécutables Windows x86 via Wine ou les pilotes NVIDIA pour PC.
