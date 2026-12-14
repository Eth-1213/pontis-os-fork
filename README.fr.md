# Pontis OS

🇬🇧 [English version](README.md)

**One Linux desktop, apps from everywhere.** Debian 13 + KDE Plasma, with a single double-click for Windows, Android and other Linux software.

Une seule distribution Linux pour ouvrir d'un double-clic les logiciels Windows, Android et d'autres Linux.

## Télécharger / Download

**[Dernière version / Latest release](https://github.com/Gmo657/pontis-os/releases/latest)**

- **Windows :** téléchargez `PontisBuilder.exe`, ouvrez-le et cliquez sur « Créer l'ISO ». Il télécharge les morceaux, les réunit et vérifie le résultat (environ 7 Go libres).
- **Linux, macOS :** téléchargez les fichiers `.part*` puis `cat pontis-os-amd64.iso.part* > pontis-os-amd64.iso`.

Session live : utilisateur `user`, mot de passe `live`.

**État : version d'essai.** L'ISO est construite automatiquement et Pontis Builder a été testé sous Windows. Le système n'a pas fait l'objet d'un test complet (démarrage, installation, applications Android) avant publication.

## Ce que fait le double-clic

| Fichier | Couche utilisée | À quoi s'attendre |
|---|---|---|
| .exe, .msi | Wine | Bon pour beaucoup de logiciels ; certains jeux et anti-triche échouent |
| .apk | Waydroid | Télécharge Android à la première fois ; les applis ARM seules échouent souvent sur PC |
| .deb | APT | Un paquet prévu pour Ubuntu peut avoir des dépendances introuvables |
| .rpm | Distrobox (Fedora) | Internet requis, premier usage long |
| .pkg.tar.zst | Distrobox (Arch) | Idem |
| .flatpak, .flatpakref | Flatpak | Fiable |
| .AppImage | natif | Fiable |
| .dmg, .pkg | 7-Zip + Darling | **Très limité.** Darling n'est pas inclus ; presque aucune appli graphique ne marche |
| .ipa (iPhone) | aucune | Non pris en charge |

## Lancer une compilation

Tout se fait depuis le navigateur, sans rien installer.

1. Ouvrez l'onglet **Actions** du dépôt.
2. Dans la liste de gauche, cliquez sur **Construire l'ISO**.
3. À droite, bouton **Run workflow** : gardez la branche `main`.
4. Choisissez le noyau :
   - `debian` : noyau signé de Debian, environ une heure ;
   - `perso` : noyau compilé avec nos options, plusieurs heures, et Secure Boot devra être désactivé.
5. Cliquez sur **Run workflow** : la compilation apparaît en haut de la liste, avec un rond orange pendant qu'elle tourne.
6. Quand le rond devient vert, ouvrez-la et téléchargez l'artefact **pontis-os-iso** tout en bas de la page : il contient l'ISO et son empreinte SHA-256.

En ligne de commande, avec GitHub CLI : `gh workflow run iso.yml -f noyau=debian`.

À savoir : une compilation peut durer jusqu'à six heures, échouer faute d'espace disque sur le serveur gratuit, et son artefact expire au bout de 90 jours. Cochez **publier** pour créer une release avec l'ISO (le numéro de version vient de `config/includes.chroot/etc/pontis/version`).

## Construire sur une machine Linux avec Docker

    docker run --rm --privileged -e NOYAU=perso -v "$PWD:/src" debian:trixie bash /src/build.sh

Prévoyez environ 40 Go libres. Résultat dans `out/`.

## Composants utilisés et licences

Pontis OS est distribué sous GNU GPLv3. Il assemble des projets libres, chacun régi par sa propre licence, dont le texte fait foi.

| Composant | Rôle | Licence |
|---|---|---|
| Noyau Linux 6.12 | noyau | GPL-2.0 |
| Debian 13 (trixie) | base du système | licences libres (GPL, LGPL, MIT, Apache-2.0, BSD) |
| KDE Plasma, SDDM, Konsole, Dolphin | bureau et outils | GPL-2.0+ et LGPL-2.1+ |
| Calamares | installateur | GPL-3.0+ |
| live-build | construction de l'ISO | GPL-3.0+ |
| Wine | exécution des .exe et .msi | LGPL-2.1+ |
| Waydroid | conteneur Android | GPL-3.0 |
| Android (AOSP) | image système Android téléchargée au premier usage | Apache-2.0, avec des composants sous d'autres licences |
| Distrobox | conteneurs Fedora et Arch | GPL-3.0 |
| Podman | moteur de conteneurs | Apache-2.0 |
| Flatpak et Flathub | applications isolées | LGPL-2.1+ (Flathub est un service tiers) |
| 7-Zip | extraction des .dmg et .pkg | LGPL-2.1+, avec la restriction unRAR |
| Firefox ESR | navigateur | MPL-2.0 |
| Darling | couche macOS, non incluse | GPL-3.0 |

Aucun de ces projets n'est affilié à Pontis OS et aucun ne cautionne cette distribution. Android et les autres marques citées appartiennent à leurs propriétaires.

## Essayer

Testez d'abord dans une machine virtuelle (VirtualBox, virt-manager) avec 4 Go de RAM ou plus.
Session live : utilisateur `user`, mot de passe `live`. L'installateur Calamares est inclus.
Pour une clé USB : balenaEtcher ou Ventoy.

- Avec le noyau `perso`, désactivez **Secure Boot** (le noyau n'est pas signé).
- Session Wayland obligatoire : c'est le choix par défaut, et les .apk ne marchent pas en X11.
- Claviers suisses et portugais, bascule par Alt+Maj.
- Waydroid fonctionne sous Wayland, et mal dans certaines machines virtuelles ou avec NVIDIA.
- Les couches de compatibilité ne sont pas des bacs à sable : un .exe malveillant peut toucher vos fichiers.
