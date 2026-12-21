#!/bin/bash
# Build directly with the Apple SDK without loading the Xcode project.
set -Eeuo pipefail
cd "$(dirname "$0")"
export SRCROOT="$PWD"
log="$PWD/installation.log"
trap 'echo "Échec. Consulte installation.log dans le dossier Mac."; open -t "$log" || true; exit 1' ERR
echo "Préparation de Pontis Builder…"
install_builder() {
    if [[ -d /Applications/Xcode.app/Contents/Developer ]]; then
        export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
    fi
    if [[ ! -f ../build.sh ]]; then
        echo "Décompresse le ZIP complet et laisse Installer.command dans Mac."
        return 1
    fi
    local sdk dir app
    sdk=$(xcrun --sdk macosx --show-sdk-version)
    if [[ ${sdk%%.*} -lt 26 || $(sw_vers -productVersion | cut -d. -f1) -lt 26 ]]; then
        echo "Il faut macOS 26 ou ultérieur et le SDK de Xcode 26 ou ultérieur."
        return 1
    fi
    dir=$(mktemp -d "$PWD/Construction-XXXXXX")
    app="$dir/Pontis.app"
    mkdir -p "$app/Contents/MacOS"
    export TARGET_BUILD_DIR="$app/Contents" UNLOCALIZED_RESOURCES_FOLDER_PATH=Resources
    bash resources.sh
    cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Pontis</string>
<key>CFBundleExecutable</key><string>Pontis</string>
<key>CFBundleIdentifier</key><string>org.pontis.builder</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSMinimumSystemVersion</key><string>26.0</string>
<key>NSPrincipalClass</key><string>NSApplication</string>
</dict></plist>
PLIST
    xcrun --sdk macosx swiftc -swift-version 5 -parse-as-library -target arm64-apple-macosx26.0 \
        -module-name PontisBuilder Engine.swift Pontis.swift -o "$app/Contents/MacOS/Pontis"
    codesign --sign - --force --entitlements Pontis.entitlements "$app"
    codesign --verify --strict "$app"
    open -R "$app"
    open "$app"
}
install_builder >"$log" 2>&1
echo "Pontis est prêt. Glisse Pontis.app dans Applications pour le garder."
