# Reprendre Pontis OS

Le travail en cours est sur **Eth-1213/pontis-os-fork**, branche **design/pulsar**. La branche main est restée inchangée. Pour reprendre depuis un nouveau clone, utiliser `git switch design/pulsar`. Les échanges se font en français.

## Priorité de la prochaine session

Obtenir une première ISO ARM64 utilisable dans UTM sur MacBook Air M4. Xcode a refusé d’ouvrir le projet. La cause exacte reste inconnue. Une solution de repli [Mac/Installer.command](Mac/Installer.command) invoque le compilateur Apple directement. Aucun résultat du Mac après cet ajout n’a encore été communiqué.

1. Reprendre depuis le ZIP complet ou le clone. Consulter [Mac/README.md](Mac/README.md). Si l’installation échoue, examiner le message exact et Mac/installation.log en masquant les chemins personnels. L’autre point d’entrée est Mac/Pontis.xcworkspace.
2. Vérifier sur macOS la compilation Swift, la signature et le démarrage de la VM. Examiner boot.log et construction.log dans le dossier de sortie si nécessaire. Les tests Linux ont vérifié la syntaxe, les ressources et simulé les commandes Apple. Ils ne valident pas Xcode, la virtualisation Apple ni l’ISO.
3. Vérifier la création de l’ISO puis la démarrer en mode **Virtualiser → Linux** dans UTM. Tester la session live, Calamares et un redémarrage sur disque virtuel. Conserver les données de toute ancienne VM. L’installation directe sur le matériel Apple est hors du périmètre actuel.

## Choix validés

- **Bureau** — concept 50 Pulsar sombre, Material 3 Expressive, dock flottant inspiré de macOS. Conserver le [logo P1 Retour original](artwork/pulsar/logo/) monochrome. Les variantes sont des archives.
- **Animations** — suivre le [prototype V7](artwork/pulsar/Pulsar-v7.html). À l’ouverture, déplacer réellement l’icône du dock vers la fenêtre comme dans le premier exemple iPad. Au retour, reprendre uniquement le mouvement final de l’icône du deuxième exemple, sans son effet de flou ni son ouverture plein écran. [Vidéo du retour](artwork/pulsar/Pulsar-v7-icone.mp4). Cette animation reste à porter au bureau natif.
- **QuickSearch V5** — [référence interactive](artwork/pulsar/QuickSearch.html). Recherche façon Spotlight en liste, sans aperçu. Deux entrées Applications et Fichiers ouvrent leurs galeries d’icônes. Aucun Launcher séparé. Alt ou Super + Espace ouvre QuickSearch, Super + A ouvre Apps, Super + E ouvre Fichiers.
- **Système actuel** — Debian 13, interface Pontis en Python et GTK 3 sur Wayland avec labwc. Plasma et KWin ont été retirés. Quelques dépendances KDE indirectes subsistent. Les scripts natifs sont sous config/includes.chroot/usr/local/bin. Le dock, les fenêtres et l’ouverture d’applications et de fichiers ont été testés dans une session Debian virtuelle. [Captures](artwork/archives/pontis-logos/pulsar.html).
- **Mac** — préférer une app minimaliste SwiftUI Liquid Glass pour macOS 27, sans Terminal au quotidien. Compiler localement sur Apple Silicon, sans émulation x86 ni lancement automatique GitHub Actions ARM64. Le projet Mac utilise Virtualization.framework, jusqu’à 8 processeurs virtuels et 6 Go de mémoire. L’image Debian est mise en cache. Le lanceur historique Pontis.command dépend toujours de Docker. Le profil tools/arm64-profile exclut Wine x86 et les pilotes PC spécifiques.
- **Mises à jour** — [Pontis Update](docs/updates.md) sépare Pulsar, Debian et Flatpak. Stable, Beta et Developer sont les trois canaux. Installation, restauration de Pulsar et rejet de paquets invalides testés en isolation. La diffusion nécessite encore une clé publique intégrée et une première publication signée. Garder la clé privée hors du dépôt. Les téléchargements différentiels restent à réaliser. La restauration couvre seulement le paquet Pulsar.

## Direction à long terme

Remplacer progressivement les dépendances par des composants Pontis, en maintenant une version utilisable. Les pistes discutées incluent un gestionnaire de fichiers, les paramètres, la gestion des paquets, un compositeur puis un noyau indépendant et ses pilotes. Ce sont des objectifs futurs. Le système actuel dépend encore de Linux. Préserver autant que possible la compatibilité avec les logiciels d’autres plateformes.

### Remplacement progressif des composants Linux

Une brique à la fois. Fait : **Fichiers** ([pontis-fichiers](config/includes.chroot/usr/local/bin/pontis-fichiers)) remplace Thunar, testé par tests/test-fichiers.py (`xvfb-run -a python3 tests/test-fichiers.py`). Pas encore validé dans une ISO. Fait aussi : **Terminal** ([pontis-terminal](config/includes.chroot/usr/local/bin/pontis-terminal), onglets, base VTE) remplace foot, testé par tests/test-terminal.py. Fait aussi : **Paramètres** ([pontis-parametres](config/includes.chroot/usr/local/bin/pontis-parametres)) pour thème, accent, fond, son, réseau, écran, veille et à propos, testé par tests/test-parametres.py. `pontis-parametres --appliquer` relance fond et veille au démarrage (remplace les lignes swaybg et swayidle de l'autostart). Fait aussi : **Texte** ([pontis-texte](config/includes.chroot/usr/local/bin/pontis-texte), remplace Mousepad, tests/test-texte.py) et **Visionneuse** ([pontis-visionneuse](config/includes.chroot/usr/local/bin/pontis-visionneuse), images et PDF, remplace Ristretto et Evince, tests/test-visionneuse.py). Fait aussi : **Archives** (pontis-archives, remplace File-roller, refuse les archives piégées, tests/test-archives.py), **Calculatrice** (pontis-calculatrice, remplace Galculator, évaluateur sans eval, tests/test-calculatrice.py) et **Tâches** (pontis-taches, remplace xfce4-taskmanager, lit /proc, tests/test-taches.py). Le clic droit de Fichiers propose Extraire ici et Compresser en ZIP. Fait aussi, dans **Paramètres** : pages **Réseau** (Wi-Fi, mot de passe par l'entrée standard), **Bluetooth**, **Imprimantes**, **Disques** (monter, démonter, éjecter ; GParted gardé pour partitionner) et **Son** (choix des périphériques), appuyées sur [systeme.py](config/includes.chroot/usr/local/lib/pontis/systeme.py), testées par tests/test-systeme.py et tests/test-parametres-systeme.py avec de faux outils. Retirés : blueman, pavucontrol, system-config-printer. Gardés volontairement : nm-connection-editor (VPN, Wi-Fi d'entreprise) et gparted. Les boutons Réseau, Bluetooth et Son de la barre ouvrent maintenant ces pages. Aucun test n'a touché un vrai NetworkManager, bluez, CUPS ou udisks : à valider dans l'ISO. Fait aussi : page **Écran** (résolution, fréquence, taille, rotation, placement de plusieurs écrans via wlr-randr ; confirmation sous 15 s sinon retour automatique ; réglage enregistré dans ~/.config/pontis/ecrans.json et réappliqué par `pontis-parametres --appliquer`) et page **Réseau avancé** (IP fixe et DNS, activer ou supprimer une connexion, import VPN WireGuard et OpenVPN, Wi-Fi masqué). wdisplays est retiré. Gardés : nm-connection-editor pour le Wi-Fi d'entreprise (802.1x) et gparted. Pas de réglage de luminosité encore. Fait aussi : **Capture** (pontis-capture, Impr écran, Maj+Impr pour une zone, Ctrl+Impr pour copier une zone ; grim, slurp et wl-copy restent les moteurs ; tests/test-capture.py) et **Notifications** (pontis-notifications, remplace mako, protocole org.freedesktop.Notifications, mode Ne pas déranger dans Paramètres ; tests/test-notifications.py, à lancer avec `dbus-run-session -- xvfb-run -a python3 tests/test-notifications.py`). Le service n'a pas été essayé sous labwc : l'affichage utilise gtk-layer-shell, testé seulement en repli sans Wayland. Verrouillage d'écran (swaylock) et agent d'authentification (polkit) volontairement pas touchés : éléments de sécurité à traiter à part. Suite proposée, éditeur de texte, visionneuse PDF et images, puis services de bureau (SDDM, swaylock, mako), puis compositeur.

### Feuille de route en 8 phases

| Phase | Objectif |
|---|---|
| 1 ✅ | Remplacer KDE Plasma par Pontis Desktop |
| 2 🔄 | Créer notre propre gestionnaire de fichiers et nos applications système (Fichiers, Terminal, Texte, Visionneuse, Archives, Calculatrice, Tâches faits ; reste à remplacer nm-connection-editor (Wi-Fi d'entreprise), gparted, la luminosité, swaylock, swaybg, l'agent polkit et le gestionnaire d'énergie) |
| 3 🔄 | Développer Pontis Settings (première version faite) et notre gestionnaire de paquets |
| 4 | Remplacer labwc par notre propre compositeur graphique |
| 5 | Remplacer progressivement les composants GNU et Debian |
| 6 | Développer notre propre noyau, **Pontis Kernel** |
| 7 | Créer nos pilotes, notre système de fichiers et nos services système |
| 8 | Supprimer complètement la dépendance à Linux |

## Archives et vérifications

[Les prototypes retenus](artwork/pulsar/) et leurs sources font référence. [Les premiers concepts](artwork/concepts/) et [les essais historiques](artwork/archives/) permettent de retrouver les alternatives et les scripts de travail. Certains scripts historiques supposent les dossiers de la session d’origine. Pour les présentations sur iPad, privilégier une page web accessible dans Safari.

Les tests pertinents incluent tests/test-pulsar.py en session labwc, tests/test-update.py avec PyQt6, tests/test-ouvrir.sh et tests/test-mac-builder.sh. Ce dernier simule l’ancien lanceur Docker. Aucun binaire Pontis.app ni ISO validée sur M4 n’est fourni ici.
