#!/bin/bash
# Vérifie l'enceinte pour de vrai (nécessite bubblewrap et la permission de créer des espaces de noms).
set -u
ici=$(cd "$(dirname "$0")/.." && pwd); bac=$ici/config/includes.chroot/usr/local/bin/pontis-bac
t=$(mktemp -d); export HOME=$t/home XDG_RUNTIME_DIR=$t/rt; mkdir -p "$HOME/Documents" "$XDG_RUNTIME_DIR"
echo secret > "$HOME/Documents/secret.txt"; echo hote > /tmp/hote-visible-$$
echec=0
verif() { if eval "$2"; then echo "ok    $1"; else echo "ÉCHEC $1"; echec=1; fi; }
sortie=$("$bac" exec essai -- sh -c 'ls "$HOME"; echo contenu > "$HOME/Pontis-Partage/depuis-enceinte.txt"; echo prive > "$HOME/propre.txt"; ls /tmp; id -u; cat "$HOME/Documents/secret.txt" 2>&1; ls /usr/bin/sh' 2>&1)
echo "$sortie"
verif "les documents sont cachés"        '! grep -qx secret <<<"$sortie" && ! grep -qx Documents <<<"$sortie"'
verif "le dossier partagé est visible"   'grep -q Pontis-Partage <<<"$sortie"'
verif "l'écriture dans le partage sort"  '[ "$(cat "$HOME/Pontis-Partage/depuis-enceinte.txt" 2>/dev/null)" = contenu ]'
verif "les données privées persistent"   '[ -f "$HOME/.local/share/pontis/home/essai/propre.txt" ]'
verif "le /tmp de l'hôte est caché"      '! grep -q hote-visible <<<"$sortie"'
verif "pas de fichier hors enceinte"     '[ ! -e "$HOME/propre.txt" ]'
"$bac" exec reseau -- true; mkdir -p "$HOME/.config/pontis/sans-reseau"; touch "$HOME/.config/pontis/sans-reseau/coupe"
reseau_ferme() { "$bac" exec coupe -- sh -c 'awk "NR>2{print \$1}" /proc/net/dev | grep -vc "^lo:"'; }
verif "réseau coupé sur demande"         '[ "$(reseau_ferme)" = 0 ]'
rm -rf "$t" /tmp/hote-visible-$$; exit $echec
