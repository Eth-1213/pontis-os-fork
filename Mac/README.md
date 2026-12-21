# Pontis Builder

**Installation rapide** — Décompresser toute l’archive puis double-cliquer sur `Mac/Installer.command`. Le script utilise le compilateur Apple directement, signe localement Pontis.app et ouvre son dossier dans le Finder. Glisser ensuite Pontis.app dans Applications. En cas d’échec, consulter `Mac/installation.log`.

Sur Mac Apple Silicon, décompresser le projet complet et ouvrir **Mac/Pontis.xcodeproj** dans Xcode 27. Choisir **My Mac** et cliquer sur ▶. Le projet utilise les contrôles Liquid Glass disponibles depuis macOS 26 et la signature locale. Pour garder l’app, ouvrir le dossier Products dans Xcode et glisser Pontis.app dans Applications.

Cliquer sur **Créer l’ISO**. Autoriser l’accès aux Téléchargements si macOS le demande. L’image Debian ARM64 officielle de 3 Go est téléchargée une fois, contrôlée par SHA-512 et mise en cache. Prévoir 35 Go libres. Chaque construction démarre une VM temporaire avec 6 Go de RAM et jusqu’à 8 processeurs virtuels. Seul le dossier de sortie est partagé avec Linux. Les paquets sont téléchargés dans la VM à chaque construction. Le bouton Annuler interrompt la tâche et peut laisser des fichiers incomplets dans ce dossier.

Après vérification SHA-256, **Afficher dans le Finder** sélectionne l’image dans Téléchargements/Pontis. Dans UTM, choisir Virtualiser → Linux. Pour intégrer de nouvelles sources, reconstruire l’app dans Xcode depuis le projet mis à jour.
