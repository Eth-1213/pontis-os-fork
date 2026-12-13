# Passerelle OS

Debian 13 + KDE Plasma, avec un double-clic unique pour les logiciels d'autres systèmes.

**État : recette de construction. Une compilation est en cours ; aucune ISO n'a encore été construite ni démarrée.**
Seul l'aiguillage des fichiers a été testé, avec de fausses commandes.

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

## Construire l'ISO avec GitHub (sans PC Linux)

1. Créez un dépôt GitHub (public : les minutes Actions sont gratuites) et envoyez-y tout ce dossier,
   **y compris le dossier caché `.github`**.
2. Onglet **Actions** > **Construire l'ISO** > **Run workflow**.
3. Choisissez `debian` pour un premier essai rapide, puis `perso` pour le noyau compilé (plusieurs heures possibles).
4. Téléchargez l'artefact `passerelle-os-iso`.

## Construire sur une machine Linux avec Docker

    docker run --rm --privileged -e NOYAU=perso -v "$PWD:/src" debian:trixie bash /src/build.sh

Prévoyez environ 40 Go libres. Résultat dans `out/`.

## Les autres projets de l'auteur

- **Wafari**, navigateur pour Windows : https://github.com/Gmo657/wafari
- **Le hub** qui rassemble les jeux : https://gmo657.github.io/
- **Neon Snake** : https://gmo657.github.io/neon-snake/
- **Neon Rift** : https://gmo657.github.io/neon-rift/
- **HTML Front** : https://gmo657.github.io/html-front/
- **Sky Hopper 3D**, **le quiz** et **le banc des langages** : accessibles depuis le hub

## Essayer

Testez d'abord dans une machine virtuelle (VirtualBox, virt-manager) avec 4 Go de RAM ou plus.
Session live : utilisateur `user`, mot de passe `live`. L'installateur Calamares est inclus.
Pour une clé USB : balenaEtcher ou Ventoy.

- Avec le noyau `perso`, désactivez **Secure Boot** (le noyau n'est pas signé).
- Session Wayland obligatoire : c'est le choix par defaut, et les .apk ne marchent pas en X11.
- Claviers suisses et portugais, bascule par Alt+Maj.
- Waydroid fonctionne sous Wayland, et mal dans certaines machines virtuelles ou avec NVIDIA.
- Les couches de compatibilité ne sont pas des bacs à sable : un .exe malveillant peut toucher vos fichiers.
