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

L’image amd64 nécessite **UTM → Émuler → x86_64**. Choisir Linux, monter l’ISO comme lecteur de démarrage et créer un disque virtuel dédié. Installer sur ce disque puis éjecter l’ISO virtuelle pour conserver les mises à jour après redémarrage. L’émulation sera plus lente que la virtualisation ARM64. Cette image ne démarre pas directement sur le M4.
