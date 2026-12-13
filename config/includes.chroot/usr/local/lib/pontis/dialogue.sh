# Messages de pontis-ouvrir et pontis-android. Avec PONTIS_GUI=1 ils sont lus par la
# fenêtre pontis-installer (lignes « @@ ») ; sinon ce sont des boîtes kdialog.
etape()  { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@ETAPE $1"; else echo "$1"; fi; }
info()   { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@OK ${1//$'\n'/ }"; else kdialog --msgbox "$1"; fi; }
doute()  { if [ -n "${PONTIS_GUI:-}" ]; then echo "@@DOUTE ${1//$'\n'/ }"; else kdialog --sorry "$1"; fi; }
erreur() {
  if [ -n "${PONTIS_GUI:-}" ]; then echo "@@ERREUR ${1//$'\n'/ }"; else kdialog --error "$1"; fi
  exit 1
}
