# Essai de Wayfire

Essai, pas encore dans l'image du système : la session habituelle (labwc) ne change pas.

- `wayfire.ini`, `demarrer`, `pontis-wayfire` : la session (raccourcis et démarrage repris de labwc).
- `pontis-anim.cpp` : l'animation du dock, mêmes courbes et durées que `pontis-fenetres.c`.
- `flou.patch` : le flou de Wayfire, limité au verre (pas aux ombres).
- `construire.sh` : construit les deux greffons à partir des sources de Wayfire 0.9.

`PONTIS_FLOU=reel` dit aux applications Pontis que le flou est fait par le gestionnaire de fenêtres.
`PONTIS_LENTEUR` ralentit l'animation ; `PONTIS_FIGE=fichier` l'arrête à un instant, pour les captures.

## Vérifié (machine virtuelle sans carte graphique, donc très lente)

Bureau, dock, barre, menus, fenêtre Applications avec flou réel ; ouverture et fermeture de Fichiers depuis le dock.

## Pas encore fait ou pas encore vérifié

- « Fermer la session » appelle encore `labwc --exit` ; la langue écrit encore dans `~/.config/labwc`.
- Barres de titre des applications non Pontis, réglages clavier, écran de verrouillage, Alt-Tab.
- Animation depuis la fenêtre Applications, depuis une icône du bureau, et réduction.
- La fluidité sur un vrai ordinateur.
