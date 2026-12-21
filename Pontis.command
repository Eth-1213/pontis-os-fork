#!/bin/bash
# Compatible with macOS system Bash 3.2.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/Applications/Docker.app/Contents/Resources/bin:$HOME/.docker/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
fail() { printf '\n%s\n' "$*" >&2; exit 1; }
echo "Pontis OS • Construction locale ARM64"
[[ $(uname -s) == Darwin && $(sysctl -n hw.optional.arm64) == 1 ]] || fail "Ce lanceur nécessite un Mac Apple Silicon."
[[ -f build.sh && -f tools/arm64-profile ]] || fail "Décompresse toute l’archive et laisse Pontis.command dans son dossier."
if ! command -v docker >/dev/null || ! open -Ra Docker >/dev/null 2>&1; then
    echo "Installe Docker Desktop pour Apple Silicon, ouvre-le puis relance Pontis.command."
    open https://docs.docker.com/desktop/setup/install/mac-install/
    exit 1
fi
echo "Démarrage de Docker Desktop…"
open -a Docker
# Never inherit a remote Docker endpoint.
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_TLS_VERIFY DOCKER_CERT_PATH
export DOCKER_CONTEXT=desktop-linux
for ((i=0; i<120; i++)); do
    docker info >/dev/null 2>&1 && break
    sleep 2
done
case "$(docker context inspect desktop-linux --format '{{.Endpoints.docker.Host}}')" in
    unix://*) ;;
    *) fail "Le moteur local de Docker Desktop est introuvable." ;;
esac
case "$(docker info --format '{{.Architecture}}')" in
    aarch64|arm64) ;;
    *) fail "Ouvre Docker Desktop sur ton Mac M4, termine sa configuration et réessaie." ;;
esac
mkdir -p "$HOME/Downloads/Pontis"
out=$(mktemp -d "$HOME/Downloads/Pontis/ARM64-XXXXXX")
log="$out/construction.log"
trap 'echo "Échec de la construction. Journal dans $log"; open "$out" || true' ERR
echo "Compilation sur ce Mac. Laisse cette fenêtre ouverte."
echo "Journal dans $log"
# Send only build inputs to the Linux filesystem. live-build needs mounts,
# Unix permissions and a privileged container in Docker Desktop's VM.
export COPYFILE_DISABLE=1
tar -cf - build.sh tools/arm64-profile tools/pulsar-package config artwork/splash.png artwork/splash.svg |
docker run --rm -i --privileged --platform linux/arm64 \
    -v pontis-trixie-arm64-cache:/work/live/cache \
    -v "$out:/export" debian:trixie bash -ec '
        test "$(dpkg --print-architecture)" = arm64
        mkdir /src
        cd /src
        tar -xf -
        chmod -R a+rX config
        bash build.sh
        cd out
        sha256sum -c pontis-os-arm64.iso.sha256
        cp pontis-os-arm64.iso pontis-os-arm64.iso.sha256 /export/
    ' 2>&1 | tee "$log"
cd "$out"
shasum -a 256 -c pontis-os-arm64.iso.sha256
trap - ERR
echo "ISO vérifiée. Dans UTM, choisis Virtualiser → Linux et sélectionne pontis-os-arm64.iso."
open -R "$out/pontis-os-arm64.iso"
open -a UTM 2>/dev/null || open https://mac.getutm.app/
