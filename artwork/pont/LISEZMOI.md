# Fond « Pont » (assistant de bienvenue)

Rendu three.js (ciel crépusculaire, eau, collines, reflet, lampadaires lumineux) d'un modèle 3D du Golden Gate au format glTF.
Le modèle (`modele.glb`) est un fichier fourni par l'auteur du projet ; il n'est pas versionné ici (licence à confirmer).

Régénérer `usr/share/wallpapers/Pontis/pont.png` :

    npm install three@0.170.0         # dans ce dossier
    cp /chemin/vers/Golden_Gate_Bridge.glb modele.glb
    python3 -m http.server 8765 &
    node rendu.js "" pont.png 2880 1800   # nécessite playwright (Chromium)

Paramètres d'URL : `cam`, `tgt`, `fov`, `sun`, `exp`, `fog` (voir scene.html).
