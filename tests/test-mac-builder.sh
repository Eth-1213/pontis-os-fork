#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HOME=$(mktemp -d)
trap 'rm -rf "$HOME"' EXIT
mkdir -p "$HOME/.docker/bin"
cd "$HOME/.docker/bin"
printf '#!/bin/bash\necho Darwin\n' > uname
printf '#!/bin/bash\necho 1\n' > sysctl
printf '#!/bin/bash\necho "$*" >> "$HOME/open"\n' > open
cat > docker <<'MOCK'
#!/bin/bash
set -eu
test "$DOCKER_CONTEXT" = desktop-linux
test -z "${DOCKER_HOST:-}"
case "$1" in
    context) echo "${ENDPOINT:-unix:///docker.sock}" ;;
    info) echo aarch64 ;;
    run)
        [[ "$*" = *"--platform linux/arm64"* ]]
        mkdir "$HOME/input"
        tar -xf - -C "$HOME/input"
        cd "$HOME/input"
        bash tools/arm64-profile config
        bash tools/pulsar-package seed
        test -s seed/pulsar.deb
        cd "$HOME"/Downloads/Pontis/ARM64-*
        echo sample > pontis-os-arm64.iso
        shasum -a 256 pontis-os-arm64.iso > pontis-os-arm64.iso.sha256
        ;;
    *) exit 1 ;;
esac
MOCK
chmod +x *
cd - >/dev/null
if ENDPOINT=tcp://remote bash Pontis.command; then exit 1; fi
DOCKER_HOST=tcp://remote bash Pontis.command
grep -q 'pontis-os-arm64.iso' "$HOME/open"
grep -q 'UTM' "$HOME/open"
