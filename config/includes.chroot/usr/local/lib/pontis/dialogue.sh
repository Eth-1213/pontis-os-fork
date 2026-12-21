# Messages de pontis-ouvrir et pontis-android. Avec PONTIS_GUI=1 ils sont lus par la
# fenêtre pontis-installer (lignes « @@ ») ; sinon ce sont des boîtes Zenity.
etape()  { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@ETAPE $1"; else echo "$1"; fi; }
info()   { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@OK ${1//$'\n'/ }"; else zenity --info --no-markup --text="$1"; fi; }
doute()  { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@DOUTE ${1//$'\n'/ }"; else zenity --warning --no-markup --text="$1"; fi; }
erreur() {
  if [ -n "${PONTIS_GUI:-}" ]; then echo "@@ERREUR ${1//$'\n'/ }"; else zenity --error --no-markup --text="$1"; fi
  exit 1
}
