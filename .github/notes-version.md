Debian 13 + KDE Plasma, avec un double-clic unique pour les programmes Windows, Android et d'autres Linux.

## Télécharger
**Sous Windows, le plus simple :** téléchargez seulement `PontisBuilder.exe`, double-cliquez, puis « Créer l'ISO ». Il télécharge les morceaux, les réunit et vérifie le résultat. Windows peut avertir que l'éditeur est inconnu (le programme n'est pas signé) : « Informations complémentaires » puis « Exécuter quand même ».

**À la main :**
L'ISO dépasse la limite de 2 Go de GitHub : elle est découpée en morceaux. Téléchargez **tous** les fichiers `pontis-os-amd64.iso.part*` puis recollez-les.

- Windows (invite de commandes, pas PowerShell) : `copy /b pontis-os-amd64.iso.part00+pontis-os-amd64.iso.part01 pontis-os-amd64.iso`
- Linux et macOS : `cat pontis-os-amd64.iso.part* > pontis-os-amd64.iso`

Vérifiez ensuite l'empreinte SHA-256 (`certutil -hashfile pontis-os-amd64.iso SHA256` sous Windows).

## Nouveautés
- Page « Pilotes et logiciels » dans l'installateur (connexion Internet nécessaire).
- Aucun navigateur web d'office : Firefox ou Chromium au choix à l'installation.
- Plus de composants pour Wine (32 bits, Vulkan, polices, .NET) et pour Android.
- Bureau à l'identité de Pontis : couleurs, barre du haut, quai flottant, écran d'ouverture ; mémoire compressée (zram).

## À savoir
Version d'essai : sa construction est automatique, mais elle n'a pas été démarrée ni testée sur une vraie machine. Android reste dépendant de la carte graphique ; le support macOS est très limité.

Session live : utilisateur `user`, mot de passe `live`.

Pontis OS est sous GPL-3.0. Les paquets Debian gardent leurs licences, et leurs sources sont disponibles sur https://sources.debian.org. Certains firmwares ne sont pas libres.
