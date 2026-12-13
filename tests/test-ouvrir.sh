#!/bin/bash
# Vérifie l'aiguillage du double-clic avec de fausses commandes (rien n'est installé).
set -u
ici=$(cd "$(dirname "$0")/.." && pwd)
t=$(mktemp -d); mkdir "$t/bin" "$t/home"
for c in passerelle-android kdialog wine pkexec waydroid flatpak distrobox setsid 7z konsole; do
  printf '#!/bin/sh\necho "%s $*" >> "%s/log"\n[ "%s $1" = "waydroid status" ] && echo "Session: RUNNING"\nexit 0\n' "$c" "$t" "$c" > "$t/bin/$c"
done
chmod +x "$t"/bin/*
echec=0
essai() { # fichier, texte attendu dans le journal
  : > "$t/log"; : > "$t/$1"
  HOME="$t/home" PATH="$t/bin:$PATH" PASSERELLE_TERM=1 XDG_SESSION_TYPE=wayland \
    "$ici/config/includes.chroot/usr/local/bin/passerelle-ouvrir" "$t/$1" </dev/null >/dev/null 2>&1
  if grep -qF -- "$2" "$t/log"; then echo "ok    $1"; else echo "ÉCHEC $1"; cat "$t/log"; echec=1; fi
}
essai "Mon Jeu.EXE"          "wine start /wait /unix"
essai setup.msi              "wine msiexec /i"
essai app.apk                "passerelle-android /"
essai outil.deb              "pkexec apt-get install -y"
essai outil.rpm              "sudo dnf install -y"
essai outil.pkg.tar.zst      "sudo pacman -U --noconfirm"
essai app.flatpakref         "flatpak install --user -y"
essai "Un Outil.AppImage"    "AppImage ajoutée"
essai app.dmg                "Aucune application"
essai "a;touch PIRATE.deb"   "pkexec apt-get install -y"
essai photo.xyz              "Format non pris en charge"
[ -e "$t/home/Applications/Un_Outil.AppImage" ] || { echo "ÉCHEC copie AppImage"; echec=1; }
[ -e PIRATE.deb ] || [ -e PIRATE ] && { echo "ÉCHEC injection"; echec=1; }
rm -rf "$t"; exit $echec
